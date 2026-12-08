import {MapViewState} from "@deck.gl/core";
import {useScopeState} from "../../../../global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {useBuildingDataContext} from "../../../../global-data-handler/BuildingDataContext.tsx";
import {quarterIdOf, ScopeLevel} from "../../../../global-data-handler/semantic-scope/scope-levels.ts";
import {useQuarterContext} from "../../../../global-data-handler/QuarterContext.tsx";
import React, {useCallback, useEffect, useMemo, useRef, useState} from "react";
import {
    CameraTarget,
    ENTER_QUARTER_ZOOM_BONUS_NARROW,
    FIT_PADDING,
    FIT_PADDING_RIGHT_COLLAPSED,
    fitBoundsTarget,
    FlyToType,
    getBoundaryBounds,
    getBoundaryCentroid,
    getNewBounds,
    INIT_VIEW_STATE,
    MapBounds,
    NARROW_MAP_WIDTH,
    NARROW_ZOOM_BUFFER,
    widthZoomOffset,
    padBounds,
    ViewportListener,
    ViewportSnapshot,
    ZOOM_BY_LEVEL
} from "./camera-helper.ts";
import {useSidebarState} from "../../features/sidebar/SidebarStateContext.tsx";


interface FlyToQuarterOptions {
    /** entering the quarter (scenario view), not just previewing it in the quarter overview */
    enter?: boolean;
}

interface PendingFit {
    bounds: MapBounds;
    enter: boolean;
    /** where the closer phone zoom centers on, see getBoundaryCentroid */
    centroid: { longitude: number, latitude: number } | null;
}

interface MapCameraContextProps {
    initViewState: MapViewState;
    applyViewStateConstraints: (vs: MapViewState) => MapViewState;
    /** Non-null when the camera should fly somewhere. */
    target: CameraTarget | null;
    flyTo: FlyToType;
    /** Fit a quarter's outline into the visible map next to the sidebar. */
    flyToQuarter: (quarterId: string, opts?: FlyToQuarterOptions) => void;
    /** Preferred zoom of a level for the current map width, see ZOOM_REFERENCE_WIDTH. */
    preferredZoom: (level: ScopeLevel) => number;
    /** Called by the map on every view state change and resize. */
    publishViewport: (snap: ViewportSnapshot) => void;
}

interface MapViewportContextProps {
    /** Latest snapshot. Read in effects/handlers, never during render. */
    viewportRef: React.RefObject<ViewportSnapshot | null>;
    subscribe: (listener: ViewportListener) => () => void;
}

const MapCameraContext = React.createContext<MapCameraContextProps | undefined>(undefined);
const MapViewportContext = React.createContext<MapViewportContextProps | undefined>(undefined);

export const useMapCameraContext = () => {
    const context = React.useContext(MapCameraContext);
    if (!context) throw new Error('useMapCameraContext must be used within a MapCameraProvider');
    return context;
};

export const useMapViewportContext = () => {
    const context = React.useContext(MapViewportContext);
    if (!context) throw new Error('useMapViewportContext must be used within a MapCameraProvider');
    return context;
};

export const MapCameraProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {
    const {scope} = useScopeState();
    const {plots, buildingDataStatus} = useBuildingDataContext();
    const {quarters, quarterLookup, previewQuarterId} = useQuarterContext();
    const {sidebarCollapsed} = useSidebarState();
    const quarterId = quarterIdOf(scope);
    const isQuarterOverview = scope.level === ScopeLevel.QuarterOverview;

    // where the camera center may go: all outlines in the overview, the entered quarter otherwise
    const activeBounds: MapBounds | null = useMemo(() => {
        if (isQuarterOverview) {
            const allBounds = getBoundaryBounds(quarters.map(q => q.boundary));
            return allBounds ? padBounds(allBounds, 0.25) : null; // no outlines yet -> don't constrain
        }
        const quarterBounds = getBoundaryBounds([quarterId ? quarterLookup[quarterId]?.boundary : null]);
        if (quarterBounds) return padBounds(quarterBounds, 0.1);
        // fallback for quarters stored without an outline
        return getNewBounds(Object.values(plots).map(p => p.model));
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [isQuarterOverview, quarters, quarterLookup, buildingDataStatus, quarterId]);

    const applyViewStateConstraints = useCallback((vs: MapViewState): MapViewState => activeBounds === null ? vs : ({
        ...vs,
        longitude: Math.min(activeBounds.maxLon, Math.max(activeBounds.minLon, vs.longitude)),
        latitude: Math.min(activeBounds.maxLat, Math.max(activeBounds.minLat, vs.latitude)),
    }), [activeBounds]);

    // ── viewport channel: no state, so no consumer ever re-renders ──
    const viewportRef = useRef<ViewportSnapshot | null>(null);
    const listeners = useRef(new Set<ViewportListener>());

    // a ref, so toggling the sidebar doesn't re-trigger the fit effect below
    const sidebarCollapsedRef = useRef(sidebarCollapsed);
    useEffect(() => {
        sidebarCollapsedRef.current = sidebarCollapsed;
    }, [sidebarCollapsed]);

    /** map width not covered by the sidebar and the button stack; on phones the open sidebar covers everything,
     *  so it's computed for the collapsed one the user comes back to */
    const visibleWidth = useCallback((snap: ViewportSnapshot): number => {
        const isNarrow = snap.width < NARROW_MAP_WIDTH;
        const sidebarBlocksRight = !sidebarCollapsedRef.current && !isNarrow;
        return snap.width - (sidebarBlocksRight ? FIT_PADDING.right : FIT_PADDING_RIGHT_COLLAPSED);
    }, []);

    // zoom the user got when entering the current quarter: the fit is right for every screen, so "back to the quarter"
    // returns there instead of a fixed level zoom
    const quarterEntryZoomRef = useRef<number | null>(null);

    const preferredZoom = useCallback((level: ScopeLevel): number => {
        if (level === ScopeLevel.ClusterOverview && quarterEntryZoomRef.current !== null) {
            return quarterEntryZoomRef.current;
        }
        const snap = viewportRef.current;
        const offset = snap ? widthZoomOffset(visibleWidth(snap)) : 0;
        const buffer = offset < 0 ? (NARROW_ZOOM_BUFFER[level] ?? 0) : 0;
        return ZOOM_BY_LEVEL[level].preferred + offset - buffer;
    }, [visibleWidth]);

    const [target, setTarget] = useState<CameraTarget | null>(null);
    const flyTo = useCallback<FlyToType>((newTarget) => {
        const {level, ...rest} = newTarget;
        setTarget(level !== undefined ? {...rest, zoom: preferredZoom(level)} : {...rest});
    }, [preferredZoom]);

    // a fit needs the map size; one requested before the map published it is applied on the first snapshot
    const pendingFitRef = useRef<PendingFit | null>(null);
    const fitZoomMax = ZOOM_BY_LEVEL[ScopeLevel.ClusterOverview].max;
    // the first fit after the map opened jumps there, so the map doesn't start with a zoom out from INIT_VIEW_STATE
    const hasFittedRef = useRef(false);

    const fitTo = useCallback(({bounds, enter, centroid}: PendingFit, snap: ViewportSnapshot) => {
        const isNarrow = snap.width < NARROW_MAP_WIDTH;
        const rightPadding = snap.width - visibleWidth(snap);
        const fit = fitBoundsTarget(bounds, snap, fitZoomMax, rightPadding);
        if (enter && isNarrow && fit.zoom !== undefined) {
            fit.zoom = Math.min(fitZoomMax, fit.zoom + ENTER_QUARTER_ZOOM_BONUS_NARROW);
            // zoomed past the outline, so center on its bulk rather than its bbox
            if (centroid) Object.assign(fit, centroid);
        }
        if (enter && fit.zoom !== undefined) quarterEntryZoomRef.current = fit.zoom;
        flyTo({...fit, instant: !hasFittedRef.current});
        hasFittedRef.current = true;
    }, [flyTo, fitZoomMax, visibleWidth]);

    const flyToQuarter = useCallback((targetQuarterId: string, opts?: FlyToQuarterOptions) => {
        const boundary = quarterLookup[targetQuarterId]?.boundary;
        const bounds = getBoundaryBounds([boundary]);
        if (!bounds) return;
        const fit: PendingFit = {bounds, enter: opts?.enter ?? false, centroid: getBoundaryCentroid(boundary)};
        const snap = viewportRef.current;
        if (!snap || snap.width === 0 || snap.height === 0) {
            pendingFitRef.current = fit;
            return;
        }
        pendingFitRef.current = null;
        fitTo(fit, snap);
    }, [quarterLookup, fitTo]);

    const publishViewport = useCallback((snap: ViewportSnapshot) => {
        viewportRef.current = snap;
        listeners.current.forEach(l => l(snap));
        if (pendingFitRef.current && snap.width > 0 && snap.height > 0) {
            const fit = pendingFitRef.current;
            pendingFitRef.current = null;
            fitTo(fit, snap);
        }
    }, [fitTo]);

    // quarter overview: picking a quarter (dropdown, map tap, coming back from a quarter) shows it on the map.
    // Lives here and not in the sidebar panel, which isn't mounted while the sidebar is collapsed.
    useEffect(() => {
        if (isQuarterOverview && previewQuarterId) flyToQuarter(previewQuarterId);
    }, [isQuarterOverview, previewQuarterId, flyToQuarter]);

    const subscribe = useCallback((listener: ViewportListener) => {
        listeners.current.add(listener);
        // Immediate call so a late subscriber positions itself without waiting for a pan.
        if (viewportRef.current) listener(viewportRef.current);
        return () => {
            listeners.current.delete(listener);
        };
    }, []);

    const camera = useMemo(
        () => ({initViewState: INIT_VIEW_STATE, applyViewStateConstraints, target, flyTo, flyToQuarter, preferredZoom, publishViewport}),
        [applyViewStateConstraints, target, flyTo, flyToQuarter, preferredZoom, publishViewport],
    );

    const viewport = useMemo(() => ({viewportRef, subscribe}), [subscribe]);

    return (
        <MapCameraContext.Provider value={camera}>
            <MapViewportContext.Provider value={viewport}>
                {children}
            </MapViewportContext.Provider>
        </MapCameraContext.Provider>
    );
};