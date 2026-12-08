import React, {useMemo} from "react";
import {
    buildBuildingNameLookup,
    buildBuildingToCluster,
    buildBuildingToMergedBuilding,
    buildCentroidLookups,
    buildClusterToMergedBuilding,
    BuildingNameLookup,
    BuildingToClusterMap,
    BuildingToMergedBuildingMap,
    buildtreetEdgeLookups,
    CentroidLookup,
    ClusterToBuildingMap,
    ClusterToMergedBuildingMap,
    ClusterToStreetEdgeMap,
    MergedBuildingToClusterMap,
    MergedBuildingToStreetEdgeMap,
    OutputToStreetEdgeMap,
    StreetToOutputEdgeMap
} from "./data-mapping-helper.ts";
import {DataStatus} from "../../../../../global-data-handler/data-helper.ts";
import {useScenarioState} from "../scenario-context/ScenarioContextManager.tsx";
import {useBuildingDataContext} from "../../../../../global-data-handler/BuildingDataContext.tsx";
import {CLUSTER_SOURCE_OPTION, ScenarioOption, ScenarioStatus} from "../scenario-context/scenario-types.ts";
import {useGraphNetworkDataContext} from "../../../../../global-data-handler/GraphNetworkContextManager.tsx";


export type ClusterMappingPayload = {
    clusterToBuilding: ClusterToBuildingMap;
    clusterToMergedBuilding: ClusterToMergedBuildingMap;
    buildingToCluster: BuildingToClusterMap;
    mergedBuildingToCluster: MergedBuildingToClusterMap;
    buildingToMergedBuilding: BuildingToMergedBuildingMap;
    buildingNameLookup: BuildingNameLookup;
    buildingCentroids: CentroidLookup;
    mergedBuildingCentroids: CentroidLookup;
    clusterCentroids: CentroidLookup;
    outputEdgeToStreetEdge: OutputToStreetEdgeMap,
    streetEdgeToOutputEdge: StreetToOutputEdgeMap,
    mergedBuildingToStreetEdge: MergedBuildingToStreetEdgeMap;
    clusterToStreetEdge: ClusterToStreetEdgeMap;
}

interface ClusterMappingContextProps extends ClusterMappingPayload {
    dataMappingStatus: DataStatus;
}


const EMPTY_CLUSTER_TO_BUILDING: ClusterToBuildingMap = Object.freeze({})
const EMPTY_CLUSTER_TO_MERGED_BUILDING: ClusterToMergedBuildingMap = Object.freeze({})
const EMPTY_BUILDING_TO_CLUSTER: MergedBuildingToClusterMap = Object.freeze({})
const EMPTY_MERGED_BUILDING_TO_CLUSTER: MergedBuildingToClusterMap = Object.freeze({})
const EMPTY_BUILDING_TO_MERGED: BuildingToMergedBuildingMap = Object.freeze({})
const EMPTY_BUILDING_NAME_LOOKUP: BuildingNameLookup = Object.freeze({})
const EMPTY_BUILDING_CENTROIDS: CentroidLookup = Object.freeze({})
const EMPTY_MERGED_BUILDING_CENTROIDS: CentroidLookup = Object.freeze({})
const EMPTY_CLUSTER_CENTROIDS: CentroidLookup = Object.freeze({})
const EMPTY_OUTPUT_TO_STREET_EDGE: OutputToStreetEdgeMap = Object.freeze({})
const EMPTY_STREET_TO_OUTPUT_EDGE: StreetToOutputEdgeMap = Object.freeze({})
const EMPTY_MERGED_BUILDING_TO_STREET_EDGE: MergedBuildingToStreetEdgeMap = Object.freeze({})
const EMPTY_CLUSTER_TO_STREET_EDGE: ClusterToStreetEdgeMap = Object.freeze({})


const DataMappingContext = React.createContext<ClusterMappingContextProps | undefined>(undefined);

export const useDataMappingContext = () => {
    const context = React.useContext(DataMappingContext);
    if (!context) {
        throw new Error("useClusterMappingContext must be used within a ClusterMappingProvider");
    }
    return context;
};

export const DataMappingProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {
    const {scenarioStatus, baseClusterScenario, inputScenario} = useScenarioState();
    const {mergedBuildingLookup, buildings, buildingDataStatus} = useBuildingDataContext();
    const {graphNetworkDataStatus, networkEdgeSegments, houseConnectionSegments} = useGraphNetworkDataContext()

    const inputsReady = scenarioStatus[CLUSTER_SOURCE_OPTION] === ScenarioStatus.ready
        && scenarioStatus[ScenarioOption.input] === ScenarioStatus.ready
        && buildingDataStatus === DataStatus.ready
        && graphNetworkDataStatus === DataStatus.ready
        && baseClusterScenario !== null
        && inputScenario !== null

    // cluster ids stay stable while the user switches views or edits custom
    const [
        clusterToBuilding,
        clusterToMergedBuilding,
        buildingToCluster,
        mergedBuildingToCluster,
        buildingToMergedBuilding,
        buildingNameLookup,
    ] = useMemo(() => {
        if (!inputsReady) return [null, null, null, null, null, null];

        const clusterToBuild = buildClusterToMergedBuilding(
            mergedBuildingLookup, baseClusterScenario
        );
        const buildToCluster = buildBuildingToCluster(
            mergedBuildingLookup, clusterToBuild["merged"]
        );
        const buildingToMergedBuilding = buildBuildingToMergedBuilding(
            mergedBuildingLookup, clusterToBuild["merged"]
        );
        const buildingNameLookup = buildBuildingNameLookup(inputScenario)

        return [
            clusterToBuild["building"],
            clusterToBuild["merged"],
            buildToCluster["building"],
            buildToCluster["merged"],
            buildingToMergedBuilding,
            buildingNameLookup,
        ]
    }, [inputsReady, mergedBuildingLookup, baseClusterScenario, inputScenario, buildings]);


    const [buildingCentroids, mergedBuildingCentroids, clusterCentroids] = useMemo(() => {

        if (!inputsReady || buildingToMergedBuilding === null || buildingToCluster === null) return [null, null, null]

        const centroids = buildCentroidLookups(
            buildings, buildingToMergedBuilding, buildingToCluster
        );
        return [
            centroids["building"],
            centroids["merged"],
            centroids["cluster"],
        ]
    }, [inputsReady, buildingToMergedBuilding, buildingToCluster]);


    const [
        streetEdgeToOutputEdge,
        outputEdgeToStreetEdge,
        mergedBuildingToStreetEdge,
        clusterToStreetEdge
    ] = useMemo(() => {

        if (!inputsReady || buildingToMergedBuilding === null) return [null, null, null, null]

        const streetEdgeLookup = buildtreetEdgeLookups(
            baseClusterScenario, buildingToMergedBuilding, networkEdgeSegments, houseConnectionSegments
        );

        return [
            streetEdgeLookup["street"],
            streetEdgeLookup["output"],
            streetEdgeLookup["merged"],
            streetEdgeLookup["cluster"],
        ]
    }, [inputsReady, buildingToMergedBuilding]);


    const currStatus = (clusterToMergedBuilding === null
        || clusterToBuilding === null
        || clusterToMergedBuilding == null
        || buildingToCluster === null
        || mergedBuildingToCluster === null
        || buildingToMergedBuilding === null
        || buildingNameLookup === null
        || buildingCentroids === null
        || mergedBuildingCentroids === null
        || clusterCentroids === null
        || outputEdgeToStreetEdge === null
        || streetEdgeToOutputEdge === null
        || mergedBuildingToStreetEdge === null
        || clusterToStreetEdge === null
    ) ? DataStatus.pending : DataStatus.ready;

    const value = useMemo(() => ({
        clusterToBuilding: clusterToBuilding ?? EMPTY_CLUSTER_TO_BUILDING,
        clusterToMergedBuilding: clusterToMergedBuilding ?? EMPTY_CLUSTER_TO_MERGED_BUILDING,
        buildingToCluster: buildingToCluster ?? EMPTY_BUILDING_TO_CLUSTER,
        mergedBuildingToCluster: mergedBuildingToCluster ?? EMPTY_MERGED_BUILDING_TO_CLUSTER,
        buildingToMergedBuilding: buildingToMergedBuilding ?? EMPTY_BUILDING_TO_MERGED,
        buildingNameLookup: buildingNameLookup ?? EMPTY_BUILDING_NAME_LOOKUP,
        buildingCentroids: buildingCentroids ?? EMPTY_BUILDING_CENTROIDS,
        mergedBuildingCentroids: mergedBuildingCentroids ?? EMPTY_MERGED_BUILDING_CENTROIDS,
        clusterCentroids: clusterCentroids ?? EMPTY_CLUSTER_CENTROIDS,
        outputEdgeToStreetEdge: outputEdgeToStreetEdge ?? EMPTY_OUTPUT_TO_STREET_EDGE,
        streetEdgeToOutputEdge: streetEdgeToOutputEdge ?? EMPTY_STREET_TO_OUTPUT_EDGE,
        mergedBuildingToStreetEdge: mergedBuildingToStreetEdge ?? EMPTY_MERGED_BUILDING_TO_STREET_EDGE,
        clusterToStreetEdge: clusterToStreetEdge ?? EMPTY_CLUSTER_TO_STREET_EDGE,
        dataMappingStatus: currStatus,
    }), [clusterToBuilding,
        clusterToMergedBuilding,
        buildingToCluster,
        mergedBuildingToCluster,
        buildingToMergedBuilding,
        buildingNameLookup,
        buildingCentroids,
        mergedBuildingCentroids,
        clusterCentroids,
        outputEdgeToStreetEdge,
        streetEdgeToOutputEdge,
        mergedBuildingToStreetEdge,
        clusterToStreetEdge,
        currStatus]);

    return (
        <DataMappingContext.Provider value={value}>
            {children}
        </DataMappingContext.Provider>
    );
};