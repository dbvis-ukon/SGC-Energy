import {useMemo} from "react";

import {Layer} from "@deck.gl/core";

import {CLUSTER_LAYER_ID} from "../../layer-context-helper.ts";

import getPolygonLayer from "../../layer-factory/polygon-layer.ts";
import {IndexedPlotData} from "../../../../../api-handler/backend-data-types.ts";
import {ClusterToMergedBuildingMap} from "../../../contexts/data/derived/data-mapping-helper.ts";
import {MergedBuildingLookup} from "../../../../../api-handler/optimization-data-types.ts";
import {MapPolygonFeatureType, PolygonCoords} from "../../../base-map-vis/map-feature-types.ts";
import {DEFAULT_COLOR_RGB} from "../../../../helper/color-helper.ts";
import {useBuildingDataContext} from "../../../../../global-data-handler/BuildingDataContext.tsx";
import {useDataMappingContext} from "../../../contexts/data/derived/DataMappingContextManager.tsx";
import {DataStatus} from "../../../../../global-data-handler/data-helper.ts";
import {
    useScopeActions,
    useScopeState
} from "../../../../../global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {isScopeAtLeast, ScopeLevel} from "../../../../../global-data-handler/semantic-scope/scope-levels.ts";
import {
    bindClusterClickInteraction,
    ClusterClickInteractionBindings,
    getClusterClickIntent
} from "./cluster-interactions.ts";
import {PolygonStyle} from "../../style-helper/map-style-types.ts";
import {layerInteraction} from "../../style-helper/map-interaction-types.ts";
import {useMapCameraContext} from "../../../contexts/camera/MapCameraContextManager.tsx";
import {useMapThemeContext} from "../../../contexts/interaction/theme-context/MapThemeContextManager.tsx";
import {useMapEncodingContext} from "../../../contexts/interaction/encoding-context/MapEncodingContextManager.tsx";
import {useDataColorAndNumberMapContext} from "../../../contexts/data/derived/DataColorAndNumberMapContextManager.tsx";
import {useIdSet} from "../../style-helper/map-style-helper.ts";
import {useHoverActions, useHoveredIdOnLayer} from "../../../contexts/interaction/HoverContext.tsx";
import {bindClusterStyle, ClusterStyleLookup, getClusterStyleLookup} from "./cluster-styles.ts";


const buildClusterPolygonFeatures = (
    plots: IndexedPlotData,
    clusterToBuilding: ClusterToMergedBuildingMap,
    mergedBuildingLookup: MergedBuildingLookup,
): MapPolygonFeatureType[] => {

    const clusterFeatures: MapPolygonFeatureType[] = []

    // there are no cluster level geometries so we simply take the polygons from the mergedBuildings and
    // explicitly don't give them a border, so they seamlessly fit together
    for (const [clusterId, mergedBuildingIds] of Object.entries(clusterToBuilding)) {

        const addedPlotIds = new Set<number>() // avoid double-coloring a plot with multiple merged buildings on it

        for (let i = 0; i < mergedBuildingIds.length; i++) {

            const mergedBuildingId = mergedBuildingIds[i]
            const currLookup = mergedBuildingLookup[mergedBuildingId];

            if (!addedPlotIds.has(currLookup.id_plot)) {
                addedPlotIds.add(currLookup.id_plot)
                const polygonCoords: PolygonCoords = plots[currLookup.id_plot].model.coordinates
                clusterFeatures.push({
                    id: clusterId, // this ensures all plots in a cluster light up
                    kind: "polygon",
                    geometry: polygonCoords,
                    color: DEFAULT_COLOR_RGB, // these will be overridden by the polygonStyles in cluster-styles.ts
                    lineColor: DEFAULT_COLOR_RGB,
                    lineWidth: 0,
                    extrusionHeight: 0,
                })
            }
        }
    }

    return clusterFeatures;
}


export function useClusterLayerBuilder(): Layer | null {
    const {scope} = useScopeState()
    const {drillTo} = useScopeActions()
    const {buildingDataStatus, plots, mergedBuildingLookup} = useBuildingDataContext()
    const {dataMappingStatus, clusterToMergedBuilding, clusterCentroids} = useDataMappingContext()
    const {onHoverId} = useHoverActions()
    const {
        outputColorMaps,
        inputColorMaps,
        editModeColorMaps,
        ColorAndNumberMapVersion
    } = useDataColorAndNumberMapContext();
    const {mapDataColorEncoding} = useMapEncodingContext();
    const {mapTheme} = useMapThemeContext();
    const {flyTo} = useMapCameraContext();


    /** Get Geometry for the layer */
    const clusterPolygonFeatures: MapPolygonFeatureType[] | null = useMemo(() => {
        if (buildingDataStatus !== DataStatus.ready || dataMappingStatus !== DataStatus.ready) {
            return null
        }
        return buildClusterPolygonFeatures(plots, clusterToMergedBuilding, mergedBuildingLookup)
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [buildingDataStatus, dataMappingStatus]); // don't depend on values only on status guaranteeing readiness of data sources


    /** Create lookups for style and interaction reacting to changes in the data these updates are rare and can be
     computationally expensive (i.e. as reaction to a click we change themes, scope, etc.)
     We use theme to distinguish between scenario input and output, as the Color Maps take care of scenario based data
     */
    const clusterStyleLookup: ClusterStyleLookup = useMemo(() => {
        return getClusterStyleLookup(
            outputColorMaps,
            inputColorMaps,
            editModeColorMaps,
            scope.level,
            mapTheme,
            mapDataColorEncoding)
    }, [outputColorMaps, inputColorMaps, editModeColorMaps, scope.level, mapTheme, mapDataColorEncoding]);

    const clusterClickInteractionLookup: ClusterClickInteractionBindings = useMemo(() => {
        return {
            intent: getClusterClickIntent(scope.level),
            centroidLookup: clusterCentroids,
            drillTo,
            flyTo,

        }
    }, [scope.level, clusterCentroids, drillTo, flyTo]);

    /** Get the current selections, updated very frequently (every render/iteration) */
    const hoveredClusterId = useHoveredIdOnLayer(CLUSTER_LAYER_ID);

    const selectedClusterId = isScopeAtLeast(scope, ScopeLevel.SingleCluster) ? scope.clusterId : null;

    const [hoveredClusterIdSet, hoveredKey] = useIdSet(hoveredClusterId);
    const [selectedClusterIdSet, selectedKey] = useIdSet(selectedClusterId);

    const newKey = `${scope.level}|${mapTheme}|${mapDataColorEncoding}|${selectedKey}|${hoveredKey}|${ColorAndNumberMapVersion}`;
    //console.log(newKey)

    /** Use lookups to determine/bind final styles and interaction handlers for this render call */
    const clusterPolygonStyle: PolygonStyle = useMemo(() => {
        return bindClusterStyle(clusterStyleLookup, selectedClusterIdSet, hoveredClusterIdSet, newKey)
    }, [clusterStyleLookup, selectedClusterIdSet, hoveredClusterIdSet, newKey]);

    const clusterPolygonInteraction: layerInteraction = useMemo(() => {
        return bindClusterClickInteraction(clusterClickInteractionLookup)
    }, [clusterClickInteractionLookup]);


    /** Create the final layer that gets drawn */
    return useMemo(() => {
        //console.log(clusterPolygonFeatures, clusterPolygonStyle);
        if (!clusterPolygonFeatures || !clusterPolygonStyle) return null;
        return getPolygonLayer({
            polygonFeatures: clusterPolygonFeatures,
            layerId: CLUSTER_LAYER_ID,
            style: clusterPolygonStyle,
            interaction: clusterPolygonInteraction,
            onHoverId
        });
    }, [clusterPolygonFeatures, clusterPolygonStyle, clusterPolygonInteraction, onHoverId]);
}


