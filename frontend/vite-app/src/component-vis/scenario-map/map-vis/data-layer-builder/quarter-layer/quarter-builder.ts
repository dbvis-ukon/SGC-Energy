import {useMemo} from "react";
import {Layer, PickingInfo} from "@deck.gl/core";
import {GeoJsonLayer} from "@deck.gl/layers";
import type {Feature, Geometry} from "geojson";

import {QUARTER_OUTLINE_LAYER_ID} from "../../layer-context-helper.ts";
import {useQuarterContext} from "../../../../../global-data-handler/QuarterContext.tsx";
import {useScopeState} from "../../../../../global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {ScopeLevel} from "../../../../../global-data-handler/semantic-scope/scope-levels.ts";
import {QuarterBoundary} from "../../../../../api-handler/optimization-data-types.ts";
import {useSidebarState} from "../../../features/sidebar/SidebarStateContext.tsx";

type QuarterFeature = Feature<Geometry, { quarterId: string }>;

// blue hue: the picked quarter stands out in a strong blue, all others are light blue outlines
const PREVIEW_FILL: [number, number, number, number] = [22, 119, 255, 70];   // antd primary
const PREVIEW_LINE: [number, number, number, number] = [22, 119, 255, 255];
const OTHER_FILL: [number, number, number, number] = [64, 150, 255, 18];
const OTHER_LINE: [number, number, number, number] = [64, 120, 200, 170];


/** Quarter outlines, only in the quarter overview. Quarters can overlap, so the picked one is drawn last (on top),
 *  clicking an outline picks that quarter like the dropdown does and opens the sidebar (collapsed by default on phones),
 *  so the enter button is always reachable from a tap on the map. */
export function useQuarterLayerBuilder(): Layer | null {
    const {scope} = useScopeState();
    const {quarters, previewQuarterId, setPreviewQuarterId} = useQuarterContext();
    const {openSidebar} = useSidebarState();
    const isQuarterOverview = scope.level === ScopeLevel.QuarterOverview;

    const features: QuarterFeature[] = useMemo(() => {
        const withBoundary = quarters.filter((q): q is typeof q & { boundary: QuarterBoundary } => q.boundary !== null);
        const ordered = [
            ...withBoundary.filter(q => q.quarter_id !== previewQuarterId),
            ...withBoundary.filter(q => q.quarter_id === previewQuarterId),
        ];
        return ordered.map(q => ({
            type: "Feature",
            geometry: q.boundary as Geometry,
            properties: {quarterId: q.quarter_id},
        }));
    }, [quarters, previewQuarterId]);

    return useMemo(() => {
        if (!isQuarterOverview || features.length === 0) return null;

        return new GeoJsonLayer<{ quarterId: string }>({
            id: QUARTER_OUTLINE_LAYER_ID,
            data: features,
            filled: true,
            stroked: true,
            getFillColor: f => f.properties.quarterId === previewQuarterId ? PREVIEW_FILL : OTHER_FILL,
            getLineColor: f => f.properties.quarterId === previewQuarterId ? PREVIEW_LINE : OTHER_LINE,
            getLineWidth: f => f.properties.quarterId === previewQuarterId ? 3 : 1.5,
            lineWidthUnits: "pixels",
            updateTriggers: {
                getFillColor: previewQuarterId,
                getLineColor: previewQuarterId,
                getLineWidth: previewQuarterId,
            },
            pickable: true,
            onClick: (info: PickingInfo<QuarterFeature>) => {
                const quarterId = info.object?.properties.quarterId;
                if (!quarterId) return;
                setPreviewQuarterId(quarterId);
                openSidebar();
            },
        });
    }, [isQuarterOverview, features, previewQuarterId, setPreviewQuarterId, openSidebar]);
}
