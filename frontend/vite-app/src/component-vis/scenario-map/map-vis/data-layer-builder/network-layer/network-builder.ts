import {Layer} from "@deck.gl/core";
import {useScopeState} from "../../../../../global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {useDataMappingContext} from "../../../contexts/data/derived/DataMappingContextManager.tsx";
import {useHoverActions, useHoveredIdOnLayer} from "../../../contexts/interaction/HoverContext.tsx";
import {useMapThemeContext} from "../../../contexts/interaction/theme-context/MapThemeContextManager.tsx";
import {useGraphNetworkDataContext} from "../../../../../global-data-handler/GraphNetworkContextManager.tsx";
import {MapPathFeatureType, MapPointFeatureType} from "../../../base-map-vis/map-feature-types.ts";
import {useMemo} from "react";
import {DataStatus} from "../../../../../global-data-handler/data-helper.ts";
import {IndexedStreetEdgeData, IndexedStreetNodeData} from "../../../../../api-handler/optimization-data-types.ts";
import {DEFAULT_COLOR_RGB} from "../../../../helper/color-helper.ts";
import {PathLayer, ScatterplotLayer} from "@deck.gl/layers";
import {
    BUILDING_LAYER_ID,
    CLUSTER_LAYER_ID,
    EDGE_LAYER_ID,
    NODE_PROVIDER_LAYER_ID
} from "../../layer-context-helper.ts";

import getPointLayer from "../../layer-factory/point-layer.ts";
import {useIdSet} from "../../style-helper/map-style-helper.ts";
import {PathStyle, PointStyle} from "../../style-helper/map-style-types.ts";
import {useMapEncodingContext} from "../../../contexts/interaction/encoding-context/MapEncodingContextManager.tsx";
import getPathLayer from "../../layer-factory/path-layer.ts";
import {bindNodeStyle, getNodeStyleLookup, NodeStyleLookup,} from "./network-style-nodes.ts";
import {bindEdgeStyle, EdgeStyleLookup, getEdgeStyleLookup,} from "./network-style-edges.ts";
import {layerInteraction} from "../../style-helper/map-interaction-types.ts";
import {getEdgeInteraction, getNodeInteraction} from "./network-interaction.ts";
import {isScopeAtLeast, ScopeLevel} from "../../../../../global-data-handler/semantic-scope/scope-levels.ts";
import {useDataColorAndNumberMapContext} from "../../../contexts/data/derived/DataColorAndNumberMapContextManager.tsx";


// TODO: create id'ed lookups for parallel cables and their type (epar: EnergyCarrierType).
//  leave out input for now and don't add anything to the side menu
export const buildNetworkFeatures = (
    streetNodes: IndexedStreetNodeData,
    streetEdges: IndexedStreetEdgeData,
    providerToStreetNodeLookup: Record<number, number>,
): [{ [id: string]: MapPointFeatureType }, { [id: string]: MapPathFeatureType }] => {

    const nodeFeatureLookup: { [id: string]: MapPointFeatureType } = {}
    const edgeFeatureLookup: { [id: string]: MapPathFeatureType } = {}


    const providerIdSet = new Set(Object.values(providerToStreetNodeLookup).map(id => String(id)));

    for (const [nodeId, nodeData] of Object.entries(streetNodes)) {

        if (!providerIdSet.has(nodeId)) {
            continue
        }

        //console.log(nodeId, nodeData.node_id);
        nodeFeatureLookup[nodeId] = {
            id: nodeId,
            kind: "point",
            geometry: nodeData.coord,
            color: DEFAULT_COLOR_RGB,
            lineColor: DEFAULT_COLOR_RGB,
            lineWidth: 0,
            radius: 0,
        }
    }

    for (const [streetEdgeId, streetEdgeData] of Object.entries(streetEdges)) {

        //console.log(edgeId, nodeData.edge_id);
        edgeFeatureLookup[streetEdgeId] = {
            id: streetEdgeId,
            kind: "path",
            geometry: streetEdgeData.node_ids.map(nodeId => streetNodes[nodeId].coord),
            color: DEFAULT_COLOR_RGB,
            width: 0,
        }
    }
    return [nodeFeatureLookup, edgeFeatureLookup];
}


export function useNetworkLayerBuilder(): { [id: string]: Layer | null } {
    const {scope} = useScopeState();
    const {
        dataMappingStatus,
        mergedBuildingToStreetEdge,
        clusterToStreetEdge,
        clusterToMergedBuilding
    } = useDataMappingContext();
    const {onHoverId} = useHoverActions();
    const {mapTheme} = useMapThemeContext();
    const {showNetwork, networkCarrier} = useMapEncodingContext()
    const {graphNetworkDataStatus, streetNodes, streetEdges, providerToStreetNodeLookup} = useGraphNetworkDataContext()
    const {outputColorMaps, outputNumberMaps} = useDataColorAndNumberMapContext()


    /** Get Geometry for the layer */
    const [nodeFeatureLookup, edgeFeatureLookup]:
        [{ [id: string]: MapPointFeatureType }, { [id: string]: MapPathFeatureType }] | [null, null] = useMemo(() => {
        if (graphNetworkDataStatus !== DataStatus.ready || dataMappingStatus !== DataStatus.ready) {
            return [null, null]
        }

        return buildNetworkFeatures(streetNodes, streetEdges, providerToStreetNodeLookup)
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [graphNetworkDataStatus, dataMappingStatus]); // don't depend on values only on status guaranteeing readiness of data sources


    /** Create lookups for style and interaction reacting to changes in the data,  */
    const networkNodeStyleLookup: NodeStyleLookup = useMemo(() => {
        return getNodeStyleLookup(
            scope.level,
        )
    }, [scope.level, mapTheme]);

    const networkEdgeStyleLookup: EdgeStyleLookup | null = useMemo(() => {

        if (edgeFeatureLookup === null) {
            return null
        }

        const edgeIdSet: Set<string> = new Set(Object.keys(edgeFeatureLookup))

        return getEdgeStyleLookup(
            edgeIdSet,
            outputColorMaps,
            outputNumberMaps,
            scope.level,
            mapTheme,
            networkCarrier
        )
    }, [scope.level, mapTheme, networkCarrier, outputColorMaps, outputNumberMaps, edgeFeatureLookup]);

    // these might become more interesting once we have a proper concept what these should do with the scoping
    const nodeInteraction: layerInteraction = useMemo(() => {
        return getNodeInteraction()
    }, [])

    const edgeInteraction: layerInteraction = useMemo(() => {
        return getEdgeInteraction()
    }, [])


    /** Get the current selections, updated very frequently and filters our network */
    const hoveredClusterId: string | null = useHoveredIdOnLayer(CLUSTER_LAYER_ID)
    const hoveredBuildingId: string | null = useHoveredIdOnLayer(BUILDING_LAYER_ID)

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

    const hoveredNodeId: string | null = useHoveredIdOnLayer(NODE_PROVIDER_LAYER_ID);
    const hoveredEdgeId: string | null = useHoveredIdOnLayer(EDGE_LAYER_ID);

    const selectedNodeId: string | null = null;

    const [hoveredNodeIdSet, hoveredNodeKey] = useIdSet(hoveredNodeId);
    const [selectedNodeIdSet, selectedNodeKey] = useIdSet(selectedNodeId);


    const hoveredEdgeIds: [string | null, string[] | undefined] = useMemo(() => {

        if (hoveredEdgeId !== null) {
            // no multi hover if we have one specific edge under us
            return [hoveredEdgeId, undefined]

        } else if (isScopeAtLeast(scope, ScopeLevel.SingleCluster)
            && hoveredBuildingId !== null
            && isHoveredBuildingInSelectedCluster
        ) {
            // here we want to highlight the edges to the individual building hovered over
            return [null, mergedBuildingToStreetEdge[hoveredBuildingId]]

        } else if (hoveredClusterId !== null) {
            // same spiel here, we want the connections to the cluster highlighted
            return [null, clusterToStreetEdge[hoveredClusterId]];
        }

        // highlight nothing
        return [null, undefined]

    }, [hoveredEdgeId, hoveredBuildingId, hoveredClusterId, clusterToStreetEdge])


    const selectedEdgeIds: [string | null, string[] | undefined] = useMemo(() => {

        if (isScopeAtLeast(scope, ScopeLevel.SingleBuilding)) {
            // guaranteed to have our buildingId
            return [null, mergedBuildingToStreetEdge[scope.buildingId]]

        } else if (isScopeAtLeast(scope, ScopeLevel.SingleCluster)) {
            // at this scope there is guaranteed a clusterId, but no single building
            return [null, clusterToStreetEdge[scope.clusterId]]
        }
        // select nothing
        return [null, undefined]

    }, [scope, mergedBuildingToStreetEdge, clusterToStreetEdge])

    const [hoveredEdgeIdSet, hoveredEdgeKey] = useIdSet(...hoveredEdgeIds);
    const [selectedEdgeIdSet, selectedEdgeKey] = useIdSet(...selectedEdgeIds);

    const newNodeKey = `${scope.level}|${mapTheme}|${networkCarrier}|${hoveredNodeKey}|${selectedNodeKey}`;
    const newEdgeKey = `${scope.level}|${mapTheme}|${networkCarrier}|${hoveredEdgeKey}|${selectedEdgeKey}`;
    // console.log(newNodeKey, hoveredNodeIdSet)
    // console.log(newEdgeKey, hoveredEdgeIdSet)


    /** Use lookups to determine/bind final styles and interaction handlers for this render call */
    const nodeStyle: PointStyle = useMemo(() => {
        return bindNodeStyle(networkNodeStyleLookup, selectedNodeIdSet, hoveredNodeIdSet, newNodeKey)
    }, [networkNodeStyleLookup, hoveredNodeIdSet, selectedNodeIdSet, newNodeKey])

    const edgeStyle: PathStyle | null = useMemo(() => {
        if (networkEdgeStyleLookup === null) {
            return null
        }

        return bindEdgeStyle(networkEdgeStyleLookup, selectedEdgeIdSet, hoveredEdgeIdSet, newEdgeKey)
    }, [networkEdgeStyleLookup, hoveredEdgeIdSet, selectedEdgeIdSet, newEdgeKey])


    /** Create the final layers that get drawn */
    const nodeLayer: ScatterplotLayer<MapPointFeatureType> | null = useMemo(() => {
        if (!showNetwork || !nodeFeatureLookup) return null;

        return getPointLayer({
            pointFeatures: Object.values(nodeFeatureLookup),
            layerId: NODE_PROVIDER_LAYER_ID,
            style: nodeStyle,
            interaction: nodeInteraction,
            onHoverId,
        });
    }, [nodeFeatureLookup, nodeStyle, nodeInteraction, onHoverId, showNetwork]);

    const edgeLayer: PathLayer<MapPathFeatureType> | null = useMemo(() => {
        if (!showNetwork || !edgeFeatureLookup || !edgeStyle) return null;

        return getPathLayer({
            pathFeatures: Object.values(edgeFeatureLookup),
            layerId: EDGE_LAYER_ID,
            style: edgeStyle,
            interaction: edgeInteraction,
            onHoverId,
        });
    }, [edgeFeatureLookup, edgeStyle, edgeInteraction, onHoverId, showNetwork]);

    return {nodeLayer, edgeLayer}
}