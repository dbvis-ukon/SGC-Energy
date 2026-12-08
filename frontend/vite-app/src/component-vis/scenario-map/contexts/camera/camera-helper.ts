import {GeoJSONGeometry} from "../../../../api-handler/backend-data-types.ts";
import {ScopeLevel} from "../../../../global-data-handler/semantic-scope/scope-levels.ts";
import {MapViewState, WebMercatorViewport} from "@deck.gl/core";
import {QuarterBoundary} from "../../../../api-handler/optimization-data-types.ts";


export type ViewportSnapshot = {
    viewState: MapViewState;
    width: number;
    height: number;
};

export type ViewportListener = (snap: ViewportSnapshot) => void;

export type CameraTarget = {
    longitude?: number;
    latitude?: number;
    zoom?: number;      // absolute level, has to be in zoom-bounds
    bearing?: number;
    /** zoom to this level's preferred zoom, adapted to the visible map width (resolved by the camera, wins over zoom) */
    level?: ScopeLevel;
    /** jump without animation, e.g. the first positioning when the map opens */
    instant?: boolean;
};

export type FlyToType = (target: CameraTarget) => void;

export interface ZoomLevel {
    min: number,
    max: number,
    preferred: number
}

export type MapBounds = {
    minLat: number,
    maxLat: number,
    minLon: number,
    maxLon: number,
};


// Constants
export const STADELHOFEN_LAT = 47.657150
export const STADELHOFEN_LON = 9.1730000

/**
 * Zoom guards per scope level. Soft: `min`/`max` bound what the user can reach,
 * `preferred` is what a fly-to targets. Ranges overlap deliberately so a user
 * can zoom across a boundary without the camera fighting them.
 *
 * At ~47.7°N, one zoom level ≈ halving the visible span:
 *   16 ≈ 1.6 km · 18 ≈ 400 m · 20 ≈ 100 m · 22 ≈ 25 m
 */
export const ZOOM_BY_LEVEL: Record<ScopeLevel, ZoomLevel> = {
    [ScopeLevel.QuarterOverview]: {min: 14, max: 19, preferred: 15},
    [ScopeLevel.ClusterOverview]: {min: 17, max: 21, preferred: 17.5},   // whole quarter visible
    [ScopeLevel.SingleCluster]: {min: 16, max: 22, preferred: 19},   // cluster fills view
    [ScopeLevel.SingleBuilding]: {min: 17, max: 22, preferred: 20},   // building plus neighbors
};

export const INIT_VIEW_STATE = {
    latitude: STADELHOFEN_LAT, // use default
    longitude: STADELHOFEN_LON,
    zoom: ZOOM_BY_LEVEL[ScopeLevel.ClusterOverview].preferred,
    minZoom: ZOOM_BY_LEVEL[ScopeLevel.QuarterOverview].min, // the overview needs to zoom out further than a quarter
    maxZoom: ZOOM_BY_LEVEL[ScopeLevel.SingleBuilding].max,
    minPitch: 0,
    maxPitch: 0,
    pitch: 0,
    bearing: 0
}

export const getNewBounds = (polygons?: GeoJSONGeometry[]): MapBounds => {

    const lats: number[] = [];
    const lons: number[] = [];

    if (polygons == undefined || polygons.length == 0) {
        lons.push(STADELHOFEN_LON)
        lats.push(STADELHOFEN_LAT)
    } else {

        for (const polygon of polygons) {
            const outerRing = polygon.coordinates[0]
            for (const currCoord of outerRing) {
                lons.push(currCoord[0])
                lats.push(currCoord[1])
            }
        }
    }

    return {
        minLat: Math.min(...lats),
        maxLat: Math.max(...lats),
        minLon: Math.min(...lons),
        maxLon: Math.max(...lons),
    }
}




// ── quarter outlines ─────────────────────────────────────────────────────

// The sidebar covers the right of the map, a fitted quarter should land in the visible part next to it
export const FIT_PADDING = {left: 70, right: 470, top: 60, bottom: 60};
// collapsed sidebar (48px) plus the control stack next to it
export const FIT_PADDING_RIGHT_COLLAPSED = 110;
// phones: entering a quarter zooms closer than the fitted outline, all badges and colors at once are too crowded there
// (+1 = half the visible span). Cluster and building zooms are unaffected.
export const ENTER_QUARTER_ZOOM_BONUS_NARROW = 1;
export const NARROW_MAP_WIDTH = 768; // antd md breakpoint, same as the collapsed-by-default sidebar

/** Visible map width the preferred zooms of ZOOM_BY_LEVEL are tuned for (desktop map next to the open sidebar).
 *  Narrower maps zoom out by log2(visible / reference), so the same ground width stays in view. Never zooms in. */
export const ZOOM_REFERENCE_WIDTH = 800;
/** Extra zoom out on narrow maps per level, on top of the width offset: a cluster spans more than its center,
 *  a building is fine with the plain offset. */
export const NARROW_ZOOM_BUFFER: Partial<Record<ScopeLevel, number>> = {
    [ScopeLevel.SingleCluster]: 0.3,
};

/** Zoom offset (≤ 0) for a map of this visible width. */
export const widthZoomOffset = (visibleWidth: number): number =>
    visibleWidth > 0 ? Math.min(0, Math.log2(visibleWidth / ZOOM_REFERENCE_WIDTH)) : 0;

/** Bounds over all outer rings of the given outlines, null when there is nothing to bound. */
export const getBoundaryBounds = (boundaries: (QuarterBoundary | null | undefined)[]): MapBounds | null => {
    const lons: number[] = [];
    const lats: number[] = [];
    for (const boundary of boundaries) {
        if (!boundary) continue;
        const polygons = boundary.type === "Polygon" ? [boundary.coordinates] : boundary.coordinates;
        for (const polygon of polygons) {
            for (const [lon, lat] of polygon[0] ?? []) { // outer ring, holes can't extend it
                lons.push(lon);
                lats.push(lat);
            }
        }
    }
    if (lons.length === 0) return null;
    return {minLat: Math.min(...lats), maxLat: Math.max(...lats), minLon: Math.min(...lons), maxLon: Math.max(...lons)};
};

/** Area centroid of the outer rings (shoelace formula, lon/lat treated as planar, fine at quarter scale).
 *  Unlike the bbox center it stays inside the bulk of an outline with long thin tails. Null for degenerate outlines. */
export const getBoundaryCentroid = (boundary: QuarterBoundary | null | undefined): { longitude: number, latitude: number } | null => {
    if (!boundary) return null;
    const polygons = boundary.type === "Polygon" ? [boundary.coordinates] : boundary.coordinates;
    let area = 0, cx = 0, cy = 0;
    for (const polygon of polygons) {
        const ring = polygon[0] ?? [];
        for (let i = 0; i < ring.length - 1; i++) {
            const [x0, y0] = ring[i];
            const [x1, y1] = ring[i + 1];
            const cross = x0 * y1 - x1 * y0;
            area += cross;
            cx += (x0 + x1) * cross;
            cy += (y0 + y1) * cross;
        }
    }
    if (Math.abs(area) < 1e-12) return null;
    return {longitude: cx / (3 * area), latitude: cy / (3 * area)};
};

/** Grow bounds by a fraction of their span on every side, so the camera can pan a bit past an outline. */
export const padBounds = (bounds: MapBounds, fraction: number): MapBounds => {
    const dLat = (bounds.maxLat - bounds.minLat) * fraction;
    const dLon = (bounds.maxLon - bounds.minLon) * fraction;
    return {
        minLat: bounds.minLat - dLat, maxLat: bounds.maxLat + dLat,
        minLon: bounds.minLon - dLon, maxLon: bounds.maxLon + dLon,
    };
};

/** Camera target that fits the bounds into the viewport, keeping the sidebar side free. */
export const fitBoundsTarget = (
    bounds: MapBounds,
    snap: ViewportSnapshot | null,
    maxZoom: number,
    rightPadding: number = FIT_PADDING.right,
): CameraTarget => {
    const center = {longitude: (bounds.minLon + bounds.maxLon) / 2, latitude: (bounds.minLat + bounds.maxLat) / 2};
    if (!snap || snap.width === 0 || snap.height === 0) return center;

    // padding can't exceed the viewport, otherwise fitBounds throws on small screens
    const padding = {
        left: Math.min(FIT_PADDING.left, snap.width * 0.1),
        right: Math.min(rightPadding, snap.width * 0.6),
        top: Math.min(FIT_PADDING.top, snap.height * 0.15),
        bottom: Math.min(FIT_PADDING.bottom, snap.height * 0.15),
    };
    const {longitude, latitude, zoom} = new WebMercatorViewport({width: snap.width, height: snap.height}).fitBounds(
        [[bounds.minLon, bounds.minLat], [bounds.maxLon, bounds.maxLat]], {padding},
    );
    return {longitude, latitude, zoom: Math.min(zoom, maxZoom)};
};
