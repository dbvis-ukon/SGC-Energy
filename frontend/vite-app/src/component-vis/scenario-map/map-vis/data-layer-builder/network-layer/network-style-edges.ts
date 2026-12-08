import {ScopeLevel} from "../../../../../global-data-handler/semantic-scope/scope-levels.ts";
import {
    ColorMap,
    ColorMapLookup,
    ColorPerInteractionLevel,
    NumberMap,
    NumberMapLookup,
    NumberPerInteractionLevel,
    PathFlags,
    PathStyle,
    pickInteractionLevel,
} from "../../style-helper/map-style-types.ts";
import {
    getColorForIdFromMap,
    getDefaultColorMap,
    getDefaultNumberMap,
    getNumberForIdFromMap,
    PATH_DEFAULT_FLAGS,
    transparentColorForId,
    zeroNumberForId
} from "../../style-helper/map-style-helper.ts";
import {
    DEFAULT_HIGHLIGHT_COLOR_RGB,
    EDGE_BASE_COLOR_RGB,
    EDGE_DARK_HIGHLIGHT_COLOR_RGB,
    EDGE_LIGHT_BASE_COLOR_RGB,
    EDGE_LIGHT_HIGHLIGHT_COLOR_RGB,
} from "../../../../helper/color-helper.ts";
import {MapThemeType} from "../../../contexts/interaction/theme-context/map-theme-helper.ts";
import {NetworkCarrierType} from "../../../contexts/interaction/encoding-context/map-encoding-types.ts";


export type EdgeStyleLookup = {
    lineColor: ColorPerInteractionLevel;
    lineWidth: NumberPerInteractionLevel;
    flags: PathFlags
}


export function getEdgeStyleLookup(
    edgeIdSet: Set<string>,
    outputColorMaps: ColorMapLookup,
    outputNumberMaps: NumberMapLookup,
    scopeLevel: ScopeLevel,
    theme: MapThemeType,
    networkCarrier: NetworkCarrierType,
): EdgeStyleLookup {


    let baseColorMap: ColorMap = getDefaultColorMap(edgeIdSet, EDGE_BASE_COLOR_RGB);
    let highlightColorMap: ColorMap = getDefaultColorMap(edgeIdSet, EDGE_DARK_HIGHLIGHT_COLOR_RGB);
    let selectedColorMap: ColorMap = getDefaultColorMap(edgeIdSet, EDGE_BASE_COLOR_RGB)

    let baseNumberMap: NumberMap = Object.hasOwn(outputNumberMaps, "baseEdgeThickness")
        ? outputNumberMaps["baseEdgeThickness"]
        : getDefaultNumberMap(edgeIdSet, 1);

    switch (theme) {
        case MapThemeType.blueprint:
            baseColorMap = getDefaultColorMap(edgeIdSet, EDGE_LIGHT_BASE_COLOR_RGB);
            highlightColorMap = getDefaultColorMap(edgeIdSet, DEFAULT_HIGHLIGHT_COLOR_RGB);
            selectedColorMap = getDefaultColorMap(edgeIdSet, EDGE_LIGHT_HIGHLIGHT_COLOR_RGB);
            break;
        case MapThemeType.input:  // Fallthrough, there is currently nothing we can encode
        case MapThemeType.scenario:
        default:
            switch (networkCarrier) {
                case NetworkCarrierType.elec:
                    if (Object.hasOwn(outputColorMaps, "elecCarrierEdgeColor")) {
                        baseColorMap = outputColorMaps["elecCarrierEdgeColor"]
                        highlightColorMap = outputColorMaps["elecCarrierEdgeColor"]
                        selectedColorMap = outputColorMaps["elecCarrierEdgeColor"]
                    }
                    if (Object.hasOwn(outputNumberMaps, "elecEdgeThickness")) {
                        baseNumberMap = outputNumberMaps["elecEdgeThickness"]
                    }
                    break;
                case NetworkCarrierType.dh:
                    if (Object.hasOwn(outputColorMaps, "dhCarrierEdgeColor")) {
                        baseColorMap = outputColorMaps["dhCarrierEdgeColor"]
                        highlightColorMap = outputColorMaps["dhCarrierEdgeColor"]
                        selectedColorMap = outputColorMaps["dhCarrierEdgeColor"]
                    }
                    if (Object.hasOwn(outputNumberMaps, "dhEdgeThickness")) {
                        baseNumberMap = outputNumberMaps["dhEdgeThickness"]
                    }
                    break;
                case NetworkCarrierType.all:
                default:
                    // just use defaults
                    break;
            }
            break;
    }

    //console.log(baseColorMap);
    //console.log(baseNumberMap);

    switch (scopeLevel) {
        case ScopeLevel.ClusterOverview:
            // show the full network and highlight the routes to the specific cluster
            return {
                lineColor: {
                    base: getColorForIdFromMap(baseColorMap, 100),
                    hover: getColorForIdFromMap(highlightColorMap, 255),
                },
                lineWidth: {
                    base: getNumberForIdFromMap(baseNumberMap, 5, 0.5),
                    hover: getNumberForIdFromMap(baseNumberMap, 7, 0.5),
                },
                flags: PATH_DEFAULT_FLAGS,
            };
        case ScopeLevel.SingleCluster:
            // only show the routes to the selected cluster
            return {
                lineColor: {
                    base: getColorForIdFromMap(baseColorMap, 32),
                    hover: getColorForIdFromMap(highlightColorMap, 255),
                    selected: getColorForIdFromMap(selectedColorMap, 255),
                    inSelectedHover: getColorForIdFromMap(selectedColorMap, 255)
                },
                lineWidth: {
                    base: getNumberForIdFromMap(baseNumberMap, 5, 0.5),
                    hover: getNumberForIdFromMap(baseNumberMap, 7, 0.5),
                    inSelectedHover: getNumberForIdFromMap(baseNumberMap, 9, 0.5),
                },
                flags: PATH_DEFAULT_FLAGS,
            };
        case ScopeLevel.SingleBuilding:
            // same as above scope
            return {
                lineColor: {
                    base: getColorForIdFromMap(baseColorMap, 16),
                    hover: getColorForIdFromMap(highlightColorMap, 255),
                    selected: getColorForIdFromMap(selectedColorMap, 255),
                    inSelectedHover: getColorForIdFromMap(selectedColorMap, 255)
                },
                lineWidth: {
                    base: getNumberForIdFromMap(baseNumberMap, 5, 0.5),
                    hover: getNumberForIdFromMap(baseNumberMap, 7, 0.5),
                },
                flags: PATH_DEFAULT_FLAGS,
            };
        default:
            // show nothing and disable picking by not filling polygons
            return {
                lineColor: {base: transparentColorForId},
                lineWidth: {base: zeroNumberForId},
                flags: {...PATH_DEFAULT_FLAGS},
            };
    }
}


/** bake scope payload + hover into plain (id) => Color closures. */
export function bindEdgeStyle(
    lookup: EdgeStyleLookup,
    selectedEdgeIdSet: Set<string>,
    hoveredEdgeIdSet: Set<string>,
    newKey: string,
): PathStyle {
    return {
        lineColorForId: pickInteractionLevel(lookup.lineColor, hoveredEdgeIdSet, selectedEdgeIdSet),
        lineWidthForId: pickInteractionLevel(lookup.lineWidth, hoveredEdgeIdSet, selectedEdgeIdSet),
        flags: lookup.flags,
        styleKey: newKey,
    };
}