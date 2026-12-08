import {useCallback, useMemo} from "react";

import {Color, Layer, type PickingInfo} from "@deck.gl/core";

import {
    BUILDING_3D_MODEL_LAYER_ID_LOOKUP,
    BUILDING_EXTRUSION_LAYER_ID,
    BUILDING_LAYER_ID,
    CLUSTER_LAYER_ID
} from "../../layer-context-helper.ts";

import getPolygonLayer from "../../layer-factory/polygon-layer.ts";
import {CombinedMeshLookup, MapPolygonFeatureType} from "../../../base-map-vis/map-feature-types.ts";
import {useBuildingDataContext} from "../../../../../global-data-handler/BuildingDataContext.tsx";
import {DataStatus} from "../../../../../global-data-handler/data-helper.ts";
import {
    useScopeActions,
    useScopeState
} from "../../../../../global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {isScopeAtLeast, ScopeLevel} from "../../../../../global-data-handler/semantic-scope/scope-levels.ts";
import {NumberMap, PolygonStyle} from "../../style-helper/map-style-types.ts";
import {layerInteraction} from "../../style-helper/map-interaction-types.ts";
import {useMapCameraContext} from "../../../contexts/camera/MapCameraContextManager.tsx";
import {
    bindBuildingStyle,
    BuildingStyleLookup,
    getBuildingExtrusionStyleLookup,
    getBuildingPolygonStyleLookup,
} from "./building-styles.ts";
import {useMapEncodingContext} from "../../../contexts/interaction/encoding-context/MapEncodingContextManager.tsx";
import {useMapThemeContext} from "../../../contexts/interaction/theme-context/MapThemeContextManager.tsx";
import {useDataMappingContext} from "../../../contexts/data/derived/DataMappingContextManager.tsx";
import {useDataColorAndNumberMapContext} from "../../../contexts/data/derived/DataColorAndNumberMapContextManager.tsx";
import {useScenarioParameterState} from "../../../contexts/data/parameter-context/ScenarioParameterContext.tsx";
import {
    bindBuildingClickInteraction,
    BuildingClickInteractionBindings,
    getBuildingClickIntent
} from "./building-interactions.ts";
import {useIdSet} from "../../style-helper/map-style-helper.ts";
import {IdHoverHandler} from "../../../contexts/interaction/interaction-types.ts";
import {useHoverActions, useHoveredIdOnLayer} from "../../../contexts/interaction/HoverContext.tsx";
import {useScenarioState} from "../../../contexts/data/scenario-context/ScenarioContextManager.tsx";
import {buildBuildingPolygonFeatures} from "./building-features.ts";
import {SurfaceKind} from "../../../../../api-handler/backend-data-types.ts";
import getSingleInstanceSimpleMeshLayer from "../../layer-factory/single-instance-simple-mesh-layer.ts";
import {PolygonLayer} from "@deck.gl/layers";


export function useBuildingLayerBuilder(): { [id: string]: Layer | null } {
    const {scope} = useScopeState()
    const {drillTo} = useScopeActions()
    const {buildingDataStatus, buildings, mergedBuildingLookup} = useBuildingDataContext()
    const {
        dataMappingStatus,
        clusterToMergedBuilding,
        mergedBuildingToCluster,
        clusterCentroids,
        buildingCentroids,
    } = useDataMappingContext()
    const {setHoverIds} = useHoverActions()
    const {
        outputColorMaps,
        inputColorMaps,
        editModeColorMaps,
        ColorAndNumberMapVersion
    } = useDataColorAndNumberMapContext();
    const {selectedScenarioOption} = useScenarioState();
    const {customEditing} = useScenarioParameterState()
    const {mapDataColorEncoding, show3DBuildings} = useMapEncodingContext();
    const {mapTheme} = useMapThemeContext();
    const {flyTo} = useMapCameraContext();


    /** Get Geometry for the layer */
    const [polygonFeatures, extrusionLookup, meshFeatures]:
        [MapPolygonFeatureType[], NumberMap, {
            [mergedBuildingId: string]: CombinedMeshLookup
        }] | [null, null, null] = useMemo(() => {
        if (buildingDataStatus !== DataStatus.ready && dataMappingStatus !== DataStatus.ready) {
            return [null, null, null]
        }
        return buildBuildingPolygonFeatures(buildings, mergedBuildingLookup)
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [buildingDataStatus, dataMappingStatus, mergedBuildingLookup]); // don't depend on values only on status guaranteeing readiness of data sources

    /** Create lookups for style and interaction reacting to changes in the data,  */
    const buildingPolygonStyleLookup: BuildingStyleLookup = useMemo(() => {
        return getBuildingPolygonStyleLookup(
            outputColorMaps,
            inputColorMaps,
            editModeColorMaps,
            scope.level,
            mapTheme,
            mapDataColorEncoding)
    }, [inputColorMaps, outputColorMaps, editModeColorMaps, scope.level, mapTheme, mapDataColorEncoding]);

    const buildingExtrusionStyleLookup: BuildingStyleLookup | null = useMemo(() => {

        if (extrusionLookup === null) {
            return null
        }

        return getBuildingExtrusionStyleLookup(
            extrusionLookup,
            outputColorMaps,
            inputColorMaps,
            editModeColorMaps,
            scope.level,
            mapTheme,
            mapDataColorEncoding)
    }, [extrusionLookup, inputColorMaps, outputColorMaps, editModeColorMaps, scope.level, mapTheme, mapDataColorEncoding]);


    const onHoveredBuildingId: IdHoverHandler = useCallback<IdHoverHandler>((_layerId: string, buildingId: string | null, info?: PickingInfo) => {
        setHoverIds([
            [CLUSTER_LAYER_ID, buildingId !== null && dataMappingStatus === DataStatus.ready ? mergedBuildingToCluster[buildingId] : null],
            [BUILDING_LAYER_ID, isScopeAtLeast(scope, ScopeLevel.SingleCluster) ? buildingId : null],
        ], info);

        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [scope, dataMappingStatus])


    /** Get the current selections, updated very frequently (every render/iteration) */
    const hoveredBuildingId: string | null = useHoveredIdOnLayer(BUILDING_LAYER_ID)
    const hoveredClusterId: string | null = useHoveredIdOnLayer(CLUSTER_LAYER_ID)


    const isHoveredBuildingInSelectedCluster: boolean = useMemo(() => {
        if (isScopeAtLeast(scope, ScopeLevel.SingleCluster)) {
            if (hoveredBuildingId !== null) {
                const selectedClusterBuildingIds: Set<string> = new Set(clusterToMergedBuilding[scope.clusterId])
                return (selectedClusterBuildingIds.has(hoveredBuildingId))
            }
        }
        return false
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [scope, hoveredBuildingId])


    const buildingClickInteractionLookup: BuildingClickInteractionBindings = useMemo(() => {
        return {
            intent: getBuildingClickIntent(scope.level, customEditing.active, isHoveredBuildingInSelectedCluster),
            centroidLookup: buildingCentroids,
            clusterLookup: {centroidLookup: clusterCentroids},
            drillTo,
            flyTo,
        }
    }, [scope, customEditing.active, isHoveredBuildingInSelectedCluster, buildingCentroids, clusterCentroids, drillTo, flyTo]);


    const hoveredBuildingIds: [string | null, string[] | undefined] = useMemo(() => {

        // we should only receive triggers for buildings when in this scope but just to make sure and the logic clearer
        if (scope.level === ScopeLevel.ClusterOverview) {
            if (hoveredClusterId !== null) {
                return [null, clusterToMergedBuilding[hoveredClusterId]]
            }
        } else if (isScopeAtLeast(scope, ScopeLevel.SingleCluster)) {
            // at this scope there is guaranteed a clusterId
            if (hoveredBuildingId !== null) {

                if (isHoveredBuildingInSelectedCluster) {
                    // hover inside the selected cluster so we target individual buildings, for singleBuilding scope selection
                    if ((scope.level === ScopeLevel.SingleBuilding && scope.buildingId === hoveredBuildingId) || customEditing.active) {
                        return [null, undefined]
                    } else {
                        return [hoveredBuildingId, undefined]
                    }
                } else {
                    return [null, clusterToMergedBuilding[mergedBuildingToCluster[hoveredBuildingId]]];
                }
            } else {
                // prevent the already selected cluster from lighting up, in there we only highlight what we want to be
                // able to click, so individual buildings
                if (hoveredClusterId !== null && hoveredClusterId !== scope.clusterId) {
                    return [null, clusterToMergedBuilding[hoveredClusterId]]
                }
            }
        }
        // highlight nothing
        return [null, undefined]

        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [scope, hoveredBuildingId, hoveredClusterId]);


    const selectedBuildingIds: [string | null, string[] | undefined] = useMemo(() => {

        if (isScopeAtLeast(scope, ScopeLevel.SingleBuilding)) {
            // guaranteed to have our buildingId
            return [scope.buildingId, undefined]

        } else if (isScopeAtLeast(scope, ScopeLevel.SingleCluster)) {
            // at this scope there is guaranteed a clusterId, but no single building
            return [null, clusterToMergedBuilding[scope.clusterId]]
        }
        // highlight nothing
        return [null, undefined]

        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [scope]);


    const [hoveredBuildingIdSet, hoveredKey] = useIdSet(...hoveredBuildingIds);
    const [selectedBuildingIdSet, selectedKey] = useIdSet(...selectedBuildingIds);

    const newKey = `${scope.level}|${selectedScenarioOption}|${mapTheme}|${mapDataColorEncoding}|${selectedKey}|${hoveredKey}|${ColorAndNumberMapVersion}`;

    /** Use lookups to determine/bind final styles and interaction handlers for this render call */
    const polygonStyle: PolygonStyle = useMemo(() => {
        return bindBuildingStyle(buildingPolygonStyleLookup, selectedBuildingIdSet, hoveredBuildingIdSet, newKey)
    }, [buildingPolygonStyleLookup, selectedBuildingIdSet, hoveredBuildingIdSet, newKey]);

    const extrusionStyle: PolygonStyle | null = useMemo(() => {
        if (!buildingExtrusionStyleLookup) {
            return null
        }
        return bindBuildingStyle(buildingExtrusionStyleLookup, selectedBuildingIdSet, hoveredBuildingIdSet, newKey)
    }, [buildingExtrusionStyleLookup, selectedBuildingIdSet, hoveredBuildingIdSet, newKey]);

    const polygonInteraction: layerInteraction = useMemo(() => {
        let clusterClickTarget = null
        if (isScopeAtLeast(scope, ScopeLevel.SingleCluster) && scope.clusterId !== hoveredClusterId) {
            clusterClickTarget = hoveredClusterId;
        }

        return bindBuildingClickInteraction(buildingClickInteractionLookup, clusterClickTarget)
    }, [scope, buildingClickInteractionLookup, hoveredClusterId]);


    /** Create the final layers that get drawn */
    const buildingPolygonLayer: PolygonLayer<MapPolygonFeatureType> | null = useMemo(() => {
        if (!polygonFeatures || !polygonStyle) return null;
        return getPolygonLayer({
            polygonFeatures,
            layerId: BUILDING_LAYER_ID,
            style: polygonStyle,
            interaction: polygonInteraction,
            onHoverId: onHoveredBuildingId
        });
    }, [polygonFeatures, polygonStyle, polygonInteraction, onHoveredBuildingId]);

    const buildingExtrusionLayer: PolygonLayer<MapPolygonFeatureType> | null = useMemo(() => {
        if (!show3DBuildings || !polygonFeatures || !extrusionStyle) return null;
        return getPolygonLayer({
            polygonFeatures,
            layerId: BUILDING_EXTRUSION_LAYER_ID,
            style: extrusionStyle,
        });
    }, [polygonFeatures, extrusionStyle, show3DBuildings]);

    const buildingMeshLayers: { [name: string]: Layer } | null = useMemo(() => {
        if (!show3DBuildings || !isScopeAtLeast(scope, ScopeLevel.SingleBuilding) || meshFeatures === null || polygonStyle === null) {
            return null
        }
        const currMeshes: CombinedMeshLookup = meshFeatures[scope.buildingId]
        const currColor: Color = polygonStyle.fillColorForId(scope.buildingId)
        const layers: { [name: string]: Layer } = {}

        for (const [meshKind, meshData] of Object.entries(currMeshes)) {
            if (meshKind === SurfaceKind.ground) {
                continue
            }

            // if (meshKind === SurfaceKind.wall) {
            //     currColor = [220, 220, 220]
            // }

            const layerIds: string[] = BUILDING_3D_MODEL_LAYER_ID_LOOKUP[meshKind]


            for (const [index, layerId] of Object.entries(layerIds)) {

                if (index == "1") {
                    // wireframe case
                    const newMeshData = structuredClone(meshData)
                    newMeshData.color = [0, 0, 0];
                    newMeshData.combinedPosition[2] += 0.1
                    layers[layerId] = getSingleInstanceSimpleMeshLayer({
                            meshData: newMeshData,
                            layerId: layerId,
                            wireframe: true,
                        }
                    )
                } else {
                    meshData.color = currColor;
                    layers[layerId] = getSingleInstanceSimpleMeshLayer({
                            meshData,
                            layerId: layerId,
                            wireframe: false,
                        }
                    )
                }
            }
        }
        return layers;


    }, [meshFeatures, polygonStyle, scope, show3DBuildings])

    /** Create the final layer that gets drawn */
    return {buildingPolygonLayer, buildingExtrusionLayer, ...buildingMeshLayers};
}


