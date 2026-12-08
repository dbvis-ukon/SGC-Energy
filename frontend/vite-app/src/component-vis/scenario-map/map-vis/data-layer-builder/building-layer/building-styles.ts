import {
    ColorForId,
    ColorMap,
    ColorMapLookup,
    ColorPerInteractionLevel,
    NumberMap,
    NumberPerInteractionLevel,
    pickInteractionLevel,
    PolygonFlags,
    PolygonStyle
} from "../../style-helper/map-style-types.ts";
import {ScopeLevel} from "../../../../../global-data-handler/semantic-scope/scope-levels.ts";
import {
    CLUSTER_DARK_HIGHLIGHT_COLOR_RGB,
    DEFAULT_DARK_HIGHLIGHT_COLOR_RGB,
    DEFAULT_HIGHLIGHT_COLOR_RGB
} from "../../../../helper/color-helper.ts";
import {
    defaultColorForId,
    getColorForIdFromMap,
    getDefaultColorForId,
    getDefaultNumberForId,
    getNumberForIdFromMap,
    oneNumberForId,
    POLYGON_DEFAULT_FLAGS,
    transparentColorForId,
    zeroNumberForId
} from "../../style-helper/map-style-helper.ts";
import {MapThemeType} from "../../../contexts/interaction/theme-context/map-theme-helper.ts";
import {MapDataColorEncodingType} from "../../../contexts/interaction/encoding-context/map-encoding-types.ts";


export type BuildingStyleLookup = {
    fillColor: ColorPerInteractionLevel;
    lineColor: ColorPerInteractionLevel;
    lineWidth: NumberPerInteractionLevel;
    extrudedHeight: NumberPerInteractionLevel;
    flags: PolygonFlags;
};


/** These Lookups seem very redundant and duplicated, but this is by design, we want to be able to adapt individually!*/

export function getEditModeBuildingPolygonStyleLookup(
    editModeColorMaps: ColorMapLookup,
    scopeLevel: ScopeLevel,
    encoding: MapDataColorEncodingType,
) {

    let baseFillColorForId: ColorForId = defaultColorForId;
    const baseLineColorForID: ColorForId = getDefaultColorForId(DEFAULT_HIGHLIGHT_COLOR_RGB);

    switch (encoding) {
        case MapDataColorEncodingType.retrofit:
        case MapDataColorEncodingType.all:
        default:
            if (Object.hasOwn(editModeColorMaps, "retrofitLowerBoundBuilding")) {
                baseFillColorForId = getColorForIdFromMap(editModeColorMaps["retrofitLowerBoundBuilding"], 200)
            }
            break;
    }


    switch (scopeLevel) {
        case ScopeLevel.ClusterOverview:
            // buildings carry the encoding; at this scope there is no selected building
            return {
                fillColor: {
                    base: baseFillColorForId,
                },
                lineColor: {
                    base: baseLineColorForID,
                },
                lineWidth: {
                    base: oneNumberForId,
                    hover: getDefaultNumberForId(2)
                },
                extrudedHeight: {base: zeroNumberForId}, // remember to also set extruded true in the flags
                flags: POLYGON_DEFAULT_FLAGS,
            };
        case ScopeLevel.SingleCluster:
            // the entered cluster buildings are visible, still no selected buildings
            return {
                fillColor: {
                    base: baseFillColorForId,
                },
                lineColor: {
                    base: baseLineColorForID,
                },
                lineWidth: {
                    base: oneNumberForId,
                    hover: getDefaultNumberForId(3),
                    selected: getDefaultNumberForId(2)
                },
                extrudedHeight: {base: zeroNumberForId,},
                flags: POLYGON_DEFAULT_FLAGS,
            };
        case ScopeLevel.SingleBuilding: // Fallthrough, we never reach this deep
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


export function getBuildingPolygonStyleLookup(
    outputColorMaps: ColorMapLookup,
    inputColorMaps: ColorMapLookup,
    editModeColorMaps: ColorMapLookup,
    scopeLevel: ScopeLevel,
    theme: MapThemeType,
    encoding: MapDataColorEncodingType,
): BuildingStyleLookup {


    // theme dependent maps to distinguish input and output views, editMode/blueprint is handled separately below!
    let baseColorMap: ColorMap = {};

    switch (theme) {
        case MapThemeType.blueprint:
            // to avoid too heavy nesting we separately cover edit mode styles here
            return getEditModeBuildingPolygonStyleLookup(editModeColorMaps, scopeLevel, encoding)
        case MapThemeType.input:
            if (Object.hasOwn(inputColorMaps, "heatDemandBuilding")) {
                baseColorMap = inputColorMaps["heatDemandBuilding"]
            }
            break;
        case MapThemeType.scenario:
        default:
            switch (encoding) {
                case MapDataColorEncodingType.retrofit:
                    if (Object.hasOwn(outputColorMaps, "retrofitProgressBuilding")) {
                        baseColorMap = outputColorMaps["retrofitProgressBuilding"]
                    }
                    break;
                case MapDataColorEncodingType.all:
                default:
                    if (Object.hasOwn(outputColorMaps, "heatDemandBuilding")) {
                        baseColorMap = outputColorMaps["heatDemandBuilding"]
                    }
                    break;
            }
            break;
    }

    switch (scopeLevel) {
        case ScopeLevel.ClusterOverview:
            // buildings carry the encoding; is no selected cluster or building
            return {
                fillColor: {
                    base: getColorForIdFromMap(baseColorMap, 200),
                    hover: getColorForIdFromMap(baseColorMap, 200),
                },
                lineColor: {base: getDefaultColorForId(CLUSTER_DARK_HIGHLIGHT_COLOR_RGB)},
                lineWidth: {
                    base: oneNumberForId,
                    hover: getDefaultNumberForId(2)
                },
                extrudedHeight: {base: zeroNumberForId},
                flags: {...POLYGON_DEFAULT_FLAGS},
            };
        case ScopeLevel.SingleCluster:
            // the entered cluster is visible, hovering over other clusters works, but selected doesn't light up anymore
            return {
                fillColor: {
                    base: getColorForIdFromMap(baseColorMap, 200),
                    hover: getColorForIdFromMap(baseColorMap, 240),
                    selected: getColorForIdFromMap(baseColorMap, 200),
                    inSelectedHover: getColorForIdFromMap(baseColorMap, 255)
                },
                lineColor: {
                    base: getDefaultColorForId(CLUSTER_DARK_HIGHLIGHT_COLOR_RGB),
                    hover: getDefaultColorForId(CLUSTER_DARK_HIGHLIGHT_COLOR_RGB, 190),
                    selected: getDefaultColorForId(CLUSTER_DARK_HIGHLIGHT_COLOR_RGB),
                    inSelectedHover: getDefaultColorForId(DEFAULT_DARK_HIGHLIGHT_COLOR_RGB)
                },
                lineWidth: {
                    base: oneNumberForId,
                    hover: getDefaultNumberForId(2),
                    selected: getDefaultNumberForId(2),
                    inSelectedHover: getDefaultNumberForId(2),
                },
                extrudedHeight: {base: zeroNumberForId},
                flags: {...POLYGON_DEFAULT_FLAGS},
            };
        case ScopeLevel.SingleBuilding:
            // individual building is selected, here we keep it similar to above as the 3D models does the heavy lifting
            return {
                fillColor: {
                    base: getColorForIdFromMap(baseColorMap, 64),
                    hover: getColorForIdFromMap(baseColorMap, 200),
                    selected: getColorForIdFromMap(baseColorMap, 255),
                },
                lineColor: {
                    base: getDefaultColorForId(CLUSTER_DARK_HIGHLIGHT_COLOR_RGB),
                    hover: getDefaultColorForId(CLUSTER_DARK_HIGHLIGHT_COLOR_RGB, 220),
                    selected: getDefaultColorForId(DEFAULT_DARK_HIGHLIGHT_COLOR_RGB),
                },
                lineWidth: {
                    base: oneNumberForId,
                    hover: getDefaultNumberForId(2),
                    selected: getDefaultNumberForId(3),
                },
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

export function getBuildingExtrusionStyleLookup(
    extrusionLookup: NumberMap,
    outputColorMaps: ColorMapLookup,
    inputColorMaps: ColorMapLookup,
    editModeColorMaps: ColorMapLookup,
    scopeLevel: ScopeLevel,
    theme: MapThemeType,
    encoding: MapDataColorEncodingType,
): BuildingStyleLookup {


    // theme dependent maps to distinguish input and output views, editMode/blueprint is handled separately below!
    let baseColorMap: ColorMap = {};
    const flags: PolygonFlags = {...POLYGON_DEFAULT_FLAGS, extruded: true, wireframe: true};

    switch (theme) {
        // edit mode/ blueprint doesn't differ too much for these extrusions so we have it here again
        case MapThemeType.blueprint:
            switch (encoding) {
                case MapDataColorEncodingType.retrofit:
                case MapDataColorEncodingType.all:
                default:
                    if (Object.hasOwn(editModeColorMaps, "retrofitLowerBoundBuilding")) {
                        baseColorMap = editModeColorMaps["retrofitLowerBoundBuilding"]
                    }
                    break;
            }
            break;
        case MapThemeType.input:
            if (Object.hasOwn(inputColorMaps, "heatDemandBuilding")) {
                baseColorMap = inputColorMaps["heatDemandBuilding"]
            }
            break;
        case MapThemeType.scenario:
        default:
            switch (encoding) {
                case MapDataColorEncodingType.retrofit:
                    if (Object.hasOwn(outputColorMaps, "retrofitProgressBuilding")) {
                        baseColorMap = outputColorMaps["retrofitProgressBuilding"]
                    }
                    break;
                case MapDataColorEncodingType.all:
                default:
                    if (Object.hasOwn(outputColorMaps, "heatDemandBuilding")) {
                        baseColorMap = outputColorMaps["heatDemandBuilding"]
                    }
                    break;
            }
            break;
    }


    switch (scopeLevel) {
        case ScopeLevel.ClusterOverview:
            // buildings carry the encoding; is no selected cluster or building
            if (theme === MapThemeType.blueprint) {
                return {
                    fillColor: {
                        base: transparentColorForId,
                        hover: getColorForIdFromMap(baseColorMap, 64),

                    },
                    lineColor: {base: getDefaultColorForId(DEFAULT_HIGHLIGHT_COLOR_RGB, 255)},
                    lineWidth: {base: zeroNumberForId}, // doesn't impact extruded wireframe!
                    extrudedHeight: {
                        base: zeroNumberForId,
                        hover: getNumberForIdFromMap(extrusionLookup, 0, 1)
                    },
                    flags: {
                        ...flags,
                        material: {ambient: 1, diffuse: 0, shininess: 0, specularColor: [0, 0, 0]}
                    },
                };
            } else {
                return {
                    fillColor: {
                        base: getColorForIdFromMap(baseColorMap, 32),
                        hover: getColorForIdFromMap(baseColorMap, 64),
                    },
                    lineColor: {
                        base: getDefaultColorForId(CLUSTER_DARK_HIGHLIGHT_COLOR_RGB, 128),
                        hover: getDefaultColorForId(DEFAULT_DARK_HIGHLIGHT_COLOR_RGB, 128)
                    },
                    lineWidth: {base: zeroNumberForId}, // doesn't impact extruded wireframe!
                    extrudedHeight: {
                        base: getNumberForIdFromMap(extrusionLookup, 0, 0.5),
                        hover: getNumberForIdFromMap(extrusionLookup, 0, 1)
                    },
                    flags: {
                        ...flags, material:
                            {ambient: 0.35, diffuse: 1, shininess: 32, specularColor: [0.15, 0.15, 0.15]}
                    },
                };
            }
        case ScopeLevel.SingleCluster:
            // the entered cluster is visible, hovering over other clusters works, but selected doesn't light up anymore
            if (theme === MapThemeType.blueprint) {
                return {
                    fillColor: {
                        base: getColorForIdFromMap(baseColorMap, 32),
                        hover: getColorForIdFromMap(baseColorMap, 64),
                        selected: getColorForIdFromMap(baseColorMap, 64),
                    },
                    lineColor: {base: getDefaultColorForId(DEFAULT_HIGHLIGHT_COLOR_RGB, 200)},
                    lineWidth: {base: zeroNumberForId}, // doesn't impact extruded wireframe!
                    extrudedHeight: {
                        base: zeroNumberForId,
                        hover: getNumberForIdFromMap(extrusionLookup, 0, 1),
                        selected: getNumberForIdFromMap(extrusionLookup, 0, 1),

                    },
                    flags: {...flags, material: {ambient: 1, diffuse: 0, shininess: 0, specularColor: [0, 0, 0]}},
                };
            } else {
                return {
                    fillColor: {
                        base: getColorForIdFromMap(baseColorMap, 32),
                        hover: getColorForIdFromMap(baseColorMap, 128),
                        selected: getColorForIdFromMap(baseColorMap, 64),
                        inSelectedHover: getColorForIdFromMap(baseColorMap, 255),
                    },
                    lineColor: {
                        base: getDefaultColorForId(DEFAULT_DARK_HIGHLIGHT_COLOR_RGB, 200),
                        inSelectedHover: getDefaultColorForId(DEFAULT_DARK_HIGHLIGHT_COLOR_RGB, 255),
                    },
                    lineWidth: {base: zeroNumberForId}, // doesn't impact extruded wireframe!
                    extrudedHeight: {
                        base: zeroNumberForId,
                        hover: getNumberForIdFromMap(extrusionLookup, 0, 1),
                        selected: getNumberForIdFromMap(extrusionLookup, 0, 1),
                        inSelectedHover: getNumberForIdFromMap(extrusionLookup, 0, 1.3)
                    },
                    flags: {...flags, material: {ambient: 0.8, diffuse: 0.6, shininess: 0, specularColor: [0, 0, 0]}},
                };
            }
        case ScopeLevel.SingleBuilding:
            return {
                fillColor: {
                    base: transparentColorForId,
                    hover: getColorForIdFromMap(baseColorMap, 200),
                },
                lineColor: {
                    base: transparentColorForId,
                    hover: getDefaultColorForId(DEFAULT_DARK_HIGHLIGHT_COLOR_RGB, 255),
                },
                lineWidth: {base: zeroNumberForId}, // doesn't impact extruded wireframe!
                extrudedHeight: {
                    base: zeroNumberForId,
                    hover: getNumberForIdFromMap(extrusionLookup, 0, 1),
                    inSelectedHover: zeroNumberForId
                },
                flags: {
                    ...flags,
                    material:
                        {ambient: 1, diffuse: 0, shininess: 0, specularColor: [0, 0, 0]}
                },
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
export function bindBuildingStyle(
    lookup: BuildingStyleLookup,
    selectedBuildingIdSet: ReadonlySet<string>,
    hoveredBuildingIdSet: ReadonlySet<string>,
    newKey: string,
): PolygonStyle {


    return {
        fillColorForId: pickInteractionLevel(lookup.fillColor, hoveredBuildingIdSet, selectedBuildingIdSet),
        lineColorForId: pickInteractionLevel(lookup.lineColor, hoveredBuildingIdSet, selectedBuildingIdSet),
        lineWidthForId: pickInteractionLevel(lookup.lineWidth, hoveredBuildingIdSet, selectedBuildingIdSet),
        extrusionHeightForId: pickInteractionLevel(lookup.extrudedHeight, hoveredBuildingIdSet, selectedBuildingIdSet),
        flags: lookup.flags,
        styleKey: newKey,
    };
}