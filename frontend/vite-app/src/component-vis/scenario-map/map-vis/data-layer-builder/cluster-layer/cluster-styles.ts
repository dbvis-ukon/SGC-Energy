import {
    ColorForId,
    ColorMapLookup,
    ColorPerInteractionLevel,
    NumberPerInteractionLevel,
    pickInteractionLevel,
    PolygonFlags,
    PolygonStyle
} from "../../style-helper/map-style-types.ts";
import {ScopeLevel} from "../../../../../global-data-handler/semantic-scope/scope-levels.ts";
import {
    getColorForIdFromMap,
    getDefaultColorForId,
    oneNumberForId,
    POLYGON_DEFAULT_FLAGS,
    transparentColorForId,
    zeroNumberForId
} from "../../style-helper/map-style-helper.ts";
import {CLUSTER_DARK_HIGHLIGHT_COLOR_RGB, CLUSTER_LIGHT_HIGHLIGHT_COLOR_RGB} from "../../../../helper/color-helper.ts";
import {MapThemeType} from "../../../contexts/interaction/theme-context/map-theme-helper.ts";
import {MapDataColorEncodingType} from "../../../contexts/interaction/encoding-context/map-encoding-types.ts";


export type ClusterStyleLookup = {
    fillColor: ColorPerInteractionLevel;
    lineColor: ColorPerInteractionLevel;
    lineWidth: NumberPerInteractionLevel;
    extrudedHeight: NumberPerInteractionLevel;
    flags: PolygonFlags;
};


export function getEditModeClusterStyles(
    editModeColorMaps: ColorMapLookup,
    scopeLevel: ScopeLevel,
    encoding: MapDataColorEncodingType,
) {

    let baseColorForId: ColorForId = transparentColorForId;
    let highlightColorForId: ColorForId = getDefaultColorForId(CLUSTER_LIGHT_HIGHLIGHT_COLOR_RGB);

    if (encoding === MapDataColorEncodingType.retrofit && Object.hasOwn(editModeColorMaps, "retrofitLowerBoundCluster")) {
        baseColorForId = getColorForIdFromMap(editModeColorMaps["retrofitLowerBoundCluster"], 128)
        highlightColorForId = getColorForIdFromMap(editModeColorMaps["retrofitLowerBoundCluster"], 160)
    }

    switch (scopeLevel) {
        case ScopeLevel.ClusterOverview:
            // buildings carry the encoding; clusters are hover targets only, at this scope there is no selected cluster
            return {
                fillColor: {
                    base: baseColorForId,
                    hover: highlightColorForId,
                },
                lineColor: {base: transparentColorForId},
                lineWidth: {base: zeroNumberForId},
                extrudedHeight: {base: zeroNumberForId},
                flags: POLYGON_DEFAULT_FLAGS,
            };
        case ScopeLevel.SingleCluster:
            // the entered cluster is visible, hovering over other clusters works, but selected doesn't light up anymore
            return {
                fillColor: {
                    base: baseColorForId,
                    hover: highlightColorForId, // double-click on a cluster does nothing so we don't mark it
                    selected: highlightColorForId,
                },
                lineColor: {
                    base: transparentColorForId,
                    selected: getDefaultColorForId(CLUSTER_LIGHT_HIGHLIGHT_COLOR_RGB),
                },
                lineWidth: {base: oneNumberForId},
                extrudedHeight: {base: zeroNumberForId},
                flags: {...POLYGON_DEFAULT_FLAGS},
            };
        case ScopeLevel.SingleBuilding: // Fallthrough, we never reach this deep
        default:
            // show nothing and disable picking by not filling polygons
            return {
                fillColor: {base: transparentColorForId},
                lineColor: {base: transparentColorForId},
                lineWidth: {base: zeroNumberForId},
                extrudedHeight: {base: oneNumberForId},
                flags: {...POLYGON_DEFAULT_FLAGS, filled: false},
            };
    }
}


export function getClusterStyleLookup(
    outputColorMaps: ColorMapLookup,
    inputColorMaps: ColorMapLookup,
    editModeColorMaps: ColorMapLookup,
    scopeLevel: ScopeLevel,
    theme: MapThemeType,
    encoding: MapDataColorEncodingType,
): ClusterStyleLookup {

    // theme dependent maps to distinguish input and output views, editMode is handled separately below!
    let baseColorForId: ColorForId = transparentColorForId;
    let highlightColorForId: ColorForId = getDefaultColorForId(CLUSTER_DARK_HIGHLIGHT_COLOR_RGB, 64)
    switch (theme) {
        case MapThemeType.blueprint:
            // to avoid too heavy nesting we separately cover edit mode styles here
            return getEditModeClusterStyles(editModeColorMaps, scopeLevel, encoding)
        case MapThemeType.input:
            if (Object.hasOwn(outputColorMaps, "retrofitNow")) {
                highlightColorForId = getColorForIdFromMap(inputColorMaps["retrofitNow"]) // a dud, there are currently no input color Maps
            } else {
                highlightColorForId = getDefaultColorForId(CLUSTER_DARK_HIGHLIGHT_COLOR_RGB)
            }

            baseColorForId = transparentColorForId
            break;
        case MapThemeType.scenario:
        default:
            if (encoding === MapDataColorEncodingType.retrofit && Object.hasOwn(outputColorMaps, "retrofitProgressCluster")) {
                baseColorForId = getColorForIdFromMap(outputColorMaps["retrofitProgressCluster"], 64)
                highlightColorForId = getColorForIdFromMap(outputColorMaps["retrofitProgressCluster"], 200)
            }
            break;
    }

    switch (scopeLevel) {
        case ScopeLevel.ClusterOverview:
            // buildings carry the encoding; clusters are hover targets only, at this scope there is no selected cluster
            return {
                fillColor: {
                    base: baseColorForId,
                    hover: highlightColorForId,
                },
                lineColor: {base: transparentColorForId},
                lineWidth: {base: zeroNumberForId},
                extrudedHeight: {base: zeroNumberForId}, // remember to also set extruded true in the flags
                flags: POLYGON_DEFAULT_FLAGS,
            };
        case ScopeLevel.SingleCluster:
            // the entered cluster is visible, hovering over other clusters works, but selected doesn't light up anymore
            return {
                fillColor: {
                    base: baseColorForId,
                    hover: highlightColorForId, // double-click on a cluster does nothing so we don't mark it
                    selected: highlightColorForId,
                },
                lineColor: {
                    base: transparentColorForId,
                    selected: highlightColorForId,
                },
                lineWidth: {base: oneNumberForId},
                extrudedHeight: {base: zeroNumberForId},
                flags: {...POLYGON_DEFAULT_FLAGS},
            };
        case ScopeLevel.SingleBuilding:
            // same as above scope
            return {
                fillColor: {
                    base: transparentColorForId,
                    hover: highlightColorForId,
                    selected: highlightColorForId,
                },
                lineColor: {
                    base: transparentColorForId,
                    selected: highlightColorForId,
                },
                lineWidth: {base: oneNumberForId},
                extrudedHeight: {base: zeroNumberForId},
                flags: {...POLYGON_DEFAULT_FLAGS},
            };
        default:
            // show nothing and disable picking by not filling polygons
            return {
                fillColor: {base: transparentColorForId},
                lineColor: {base: transparentColorForId},
                lineWidth: {base: zeroNumberForId},
                extrudedHeight: {base: zeroNumberForId},
                flags: {...POLYGON_DEFAULT_FLAGS, filled: false},
            };
    }
}


/** bake scope payload + hover into plain (id) => Color closures. */
export function bindClusterStyle(
    lookup: ClusterStyleLookup,
    selectedClusterIdSet: Set<string>,
    hoveredClusterIdSet: Set<string>,
    newKey: string,
): PolygonStyle {

    return {
        fillColorForId: pickInteractionLevel(lookup.fillColor, hoveredClusterIdSet, selectedClusterIdSet),
        lineColorForId: pickInteractionLevel(lookup.lineColor, hoveredClusterIdSet, selectedClusterIdSet),
        lineWidthForId: pickInteractionLevel(lookup.lineWidth, hoveredClusterIdSet, selectedClusterIdSet),
        extrusionHeightForId: pickInteractionLevel(lookup.extrudedHeight, hoveredClusterIdSet, selectedClusterIdSet),
        flags: lookup.flags,
        styleKey: newKey,
    };
}