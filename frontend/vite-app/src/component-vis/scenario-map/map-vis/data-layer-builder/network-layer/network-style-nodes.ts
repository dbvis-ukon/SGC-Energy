import {
    ColorPerInteractionLevel,
    NumberPerInteractionLevel,
    pickInteractionLevel,
    PointFlags,
    PointStyle
} from "../../style-helper/map-style-types.ts";
import {ScopeLevel} from "../../../../../global-data-handler/semantic-scope/scope-levels.ts";
import {
    getDefaultColorForId,
    getDefaultNumberForId,
    oneNumberForId,
    POINT_DEFAULT_FLAGS,
    transparentColorForId,
    zeroNumberForId
} from "../../style-helper/map-style-helper.ts";
import {CLUSTER_DARK_HIGHLIGHT_COLOR_RGB, DEFAULT_COLOR_RGB, RED_COLOR_RGB} from "../../../../helper/color-helper.ts";

export type NodeStyleLookup = {
    fillColor: ColorPerInteractionLevel;
    lineColor: ColorPerInteractionLevel;
    lineWidth: NumberPerInteractionLevel;
    radius: NumberPerInteractionLevel;
    flags: PointFlags;
}

export function getNodeStyleLookup(
    scopeLevel: ScopeLevel,
): NodeStyleLookup {

    switch (scopeLevel) {
        case ScopeLevel.ClusterOverview:
            // show the full network and highlight the routes to the specific cluster
            return {
                fillColor: {
                    base: getDefaultColorForId(DEFAULT_COLOR_RGB, 255),
                    hover: getDefaultColorForId(RED_COLOR_RGB, 255),
                },
                lineColor: {
                    base: transparentColorForId,
                    hover: getDefaultColorForId(CLUSTER_DARK_HIGHLIGHT_COLOR_RGB)
                },
                lineWidth: {
                    base: getDefaultNumberForId(0.1),
                    hover: getDefaultNumberForId(0.5)
                },
                radius: {
                    base: getDefaultNumberForId(1),
                    hover: getDefaultNumberForId(1.1)
                },
                flags: POINT_DEFAULT_FLAGS,
            };
        case ScopeLevel.SingleCluster:
            // only show the routes to the selected cluster
            return {
                fillColor: {base: getDefaultColorForId(DEFAULT_COLOR_RGB),},
                lineColor: {
                    base: transparentColorForId,
                    hover: getDefaultColorForId(CLUSTER_DARK_HIGHLIGHT_COLOR_RGB)
                },
                lineWidth: {base: oneNumberForId},
                radius: {base: oneNumberForId},
                flags: POINT_DEFAULT_FLAGS,
            };
        case ScopeLevel.SingleBuilding:
            // same as above scope
            return {
                fillColor: {base: getDefaultColorForId(DEFAULT_COLOR_RGB),},
                lineColor: {
                    base: transparentColorForId,
                    hover: getDefaultColorForId(CLUSTER_DARK_HIGHLIGHT_COLOR_RGB)
                },
                lineWidth: {base: oneNumberForId},
                radius: {base: oneNumberForId},
                flags: POINT_DEFAULT_FLAGS,
            };
        default:
            // show nothing and disable picking by not filling polygons
            return {
                fillColor: {base: transparentColorForId},
                lineColor: {base: transparentColorForId},
                lineWidth: {base: zeroNumberForId},
                radius: {base: zeroNumberForId},
                flags: {...POINT_DEFAULT_FLAGS, filled: false},
            };
    }
}


/** bake scope payload + hover into plain (id) => Color closures. */
export function bindNodeStyle(
    lookup: NodeStyleLookup,
    selectedNodeIdSet: Set<string>,
    hoveredNodeIdSet: Set<string>,
    newKey: string,
): PointStyle {

    return {
        fillColorForId: pickInteractionLevel(lookup.fillColor, hoveredNodeIdSet, selectedNodeIdSet),
        lineColorForId: pickInteractionLevel(lookup.lineColor, hoveredNodeIdSet, selectedNodeIdSet),
        lineWidthForId: pickInteractionLevel(lookup.lineWidth, hoveredNodeIdSet, selectedNodeIdSet),
        radiusForId: pickInteractionLevel(lookup.radius, hoveredNodeIdSet, selectedNodeIdSet),
        flags: lookup.flags,
        styleKey: newKey,
    };
}
