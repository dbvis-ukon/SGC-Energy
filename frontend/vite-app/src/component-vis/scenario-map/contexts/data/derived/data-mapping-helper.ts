import {
    MergedBuildingLookup,
    ScenarioNetworkInput,
    ScenarioNetworkOutput
} from "../../../../../api-handler/optimization-data-types.ts";
import {IndexedBuildingData} from "../../../../../api-handler/backend-data-types.ts";
import {Coord} from "../../../base-map-vis/map-feature-types.ts";


export interface ClusterToBuildingMap {
    [key: string]: string[]
}

export type ClusterToMergedBuildingMap = ClusterToBuildingMap

export interface BuildingToClusterMap {
    [key: string]: string
}

export type MergedBuildingToClusterMap = BuildingToClusterMap

export interface BuildingToMergedBuildingMap {
    [key: string]: string
}

export interface BuildingNameLookup {
    [key: string]: string | null
}

export interface CentroidLookup {
    [key: string]: Coord
}

export interface StreetToOutputEdgeMap {
    [key: string]: string[]
}

export interface OutputToStreetEdgeMap {
    [key: string]: string[]
}

export type ClusterToStreetEdgeMap = OutputToStreetEdgeMap
export type MergedBuildingToStreetEdgeMap = ClusterToStreetEdgeMap

export const buildClusterToMergedBuilding = (
    mergedBuildingLookup: MergedBuildingLookup,
    scenario: ScenarioNetworkOutput | ScenarioNetworkInput,
): { "merged": ClusterToMergedBuildingMap, "building": ClusterToBuildingMap } => {
    const clusterToBuildingMap: Record<string, string[]> = {}
    const clusterToMergedBuildingMap: Record<string, string[]> = {}

    for (const mergedBuilding of scenario.buildings) {
        const currClusterId: string = String(mergedBuilding.cluster_id)

        // skip unused/unmatched ids
        if (mergedBuildingLookup[mergedBuilding.id] == undefined) {
            console.warn("No mergedLookup found.")
            continue
        }

        // nullish assignment if we don't already have an array we create a new one
        clusterToMergedBuildingMap[currClusterId] ??= []
        clusterToMergedBuildingMap[currClusterId].push(String(mergedBuilding.id))

        clusterToBuildingMap[currClusterId] ??= []
        clusterToBuildingMap[currClusterId].push(String(mergedBuildingLookup[mergedBuilding.id].ids_merged))
    }
    return {"merged": clusterToMergedBuildingMap, "building": clusterToBuildingMap}
}

export const buildBuildingToCluster = (
    mergedBuildingLookup: MergedBuildingLookup,
    clusterToMergedBuildingMap: ClusterToMergedBuildingMap,
): { "merged": MergedBuildingToClusterMap, "building": BuildingToClusterMap } => {

    const buildingToClusterMap: Record<string, string> = {};
    const mergedBuildingToClusterMap: Record<string, string> = {}

    for (const [clusterId, mergedBuildingIds] of Object.entries(clusterToMergedBuildingMap)) {
        for (const mergedBuildingId of mergedBuildingIds) {
            for (const buildingId of mergedBuildingLookup[mergedBuildingId].ids_merged) {
                // this should be a 1:1 map as no mergedBuilding can be in multiple clusters at once
                buildingToClusterMap[buildingId] = clusterId;
            }
            mergedBuildingToClusterMap[mergedBuildingId] = clusterId;
        }
    }
    return {"merged": mergedBuildingToClusterMap, "building": buildingToClusterMap};
}

export const buildBuildingToMergedBuilding = (
    mergedBuildingLookup: MergedBuildingLookup,
    clusterToMergedBuildingMap: ClusterToMergedBuildingMap,
): BuildingToMergedBuildingMap => {
    const buildingToMergedBuildingMap: Record<string, string> = {};
    for (const mergedBuildingIds of Object.values(clusterToMergedBuildingMap)) {
        for (const mergedBuildingId of mergedBuildingIds) {
            const lookup = mergedBuildingLookup[mergedBuildingId];
            if (!lookup) continue;
            for (const buildingId of lookup.ids_merged) {
                buildingToMergedBuildingMap[String(buildingId)] = String(mergedBuildingId);
            }
        }
    }
    return buildingToMergedBuildingMap;
}

export const buildBuildingNameLookup = (
    inputScenario: ScenarioNetworkInput,
): BuildingNameLookup => {
    const map: Record<string, string | null> = {};
    for (const building of inputScenario.buildings) {
        map[String(building.id)] = building.name ? String(building.name) : null;
    }
    return map;
}


type Vec = readonly number[];
type Centroid<T extends Vec> = { -readonly [K in keyof T]: number };

function getCentroid<T extends Vec>(points: readonly T[]): Centroid<T> {
    if (points.length === 0) throw new Error("centroid of empty point set");

    const dim = points[0].length;
    const sums = new Array<number>(dim).fill(0);

    for (const p of points) {
        for (let i = 0; i < dim; i++) sums[i] += p[i];
    }

    const n = points.length;
    for (let i = 0; i < dim; i++) sums[i] /= n;

    return sums as Centroid<T>;
}


export const buildCentroidLookups = (
    buildings: IndexedBuildingData,
    buildingToMergedBuilding: BuildingToMergedBuildingMap,
    buildingToCluster: BuildingToClusterMap,
): { "cluster": CentroidLookup, "merged": CentroidLookup, "building": CentroidLookup } => {

    const clusterToCentroids: Record<string, Coord> = {};
    const mergedBuildingToCentroids: Record<string, Coord> = {};
    const buildingToCentroids: Record<string, Coord> = {};

    // helper structures for bookkeeping
    const mergedBuildingToBuildingAnchorsMap: Record<string, Coord[]> = {};
    const clusterToBuildingAnchorsMap: Record<string, Coord[]> = {}

    for (const building of Object.values(buildings)) {

        // Lookup chain
        const currBuildingId: string = String(building.id)

        const currCluster: string = buildingToCluster[currBuildingId]
        const currMergedBuildingId: string = buildingToMergedBuilding[currBuildingId]


        // Some buildings didn't make it into mergedBuildings and therefore clusters, so we skip them here
        if (currCluster) {
            const outerRing: Coord[] = building.model.geometry.coordinates[0]
            if (outerRing !== undefined && outerRing.length > 0) {
                const anchor: Coord = getCentroid(outerRing)

                buildingToCentroids[currBuildingId] = anchor;

                if (!Object.hasOwn(clusterToBuildingAnchorsMap, currCluster)) {
                    clusterToBuildingAnchorsMap[currCluster] = [anchor];
                } else {
                    clusterToBuildingAnchorsMap[currCluster].push(anchor);
                }

                if (!Object.hasOwn(mergedBuildingToBuildingAnchorsMap, currCluster)) {
                    mergedBuildingToBuildingAnchorsMap[currMergedBuildingId] = [anchor];
                } else {
                    mergedBuildingToBuildingAnchorsMap[currMergedBuildingId].push(anchor)
                }
            }
        }
    }

    for (const [clusterId, anchors] of Object.entries(clusterToBuildingAnchorsMap)) {
        clusterToCentroids[clusterId] = getCentroid(anchors)
    }

    for (const [mergedBuildingId, anchors] of Object.entries(mergedBuildingToBuildingAnchorsMap)) {
        mergedBuildingToCentroids[mergedBuildingId] = getCentroid(anchors)
    }

    return {"cluster": clusterToCentroids, "merged": mergedBuildingToCentroids, "building": buildingToCentroids};
}

export const buildtreetEdgeLookups = (
    scenario: ScenarioNetworkOutput,
    buildingToMergedBuilding: BuildingToMergedBuildingMap,
    networkEdgeSegments: Record<number, number[]>, // network edge id (CleanEdgeInput/CleanEdgeOutput) -> [street_edge_id, ...],
    // network edge id (house connection edge, CleanEdgeInput/CleanEdgeOutput) -> {building_id: [street_edge_id, ...]}, ordered provider->house
    houseConnectionSegments: Record<number, Record<number, number[]>>,
): {
    "street": StreetToOutputEdgeMap,
    "output": OutputToStreetEdgeMap,
    "cluster": ClusterToStreetEdgeMap,
    "merged": MergedBuildingToStreetEdgeMap
} => {

    const streetEdgeToOutput: Record<string, Set<string>> = {};
    const outputEdgeToStreetEdges: Record<string, string[]> = {};
    const clusterToStreetEdge: Record<string, string[]> = {}
    const mergedBuildingToStreetEdge: Record<string, string[]> = {}

    for (const edge of scenario.edges) {

        const currOutputEdgeId = String(edge.id)

        if (edge.id in networkEdgeSegments) {
            //console.log(networkEdgeSegments);
            for (const streetEdgeId of networkEdgeSegments[edge.id]) {

                const currStreetEdgeId: string = String(streetEdgeId)

                streetEdgeToOutput[currStreetEdgeId] ??= new Set<string>()
                streetEdgeToOutput[currStreetEdgeId].add(currOutputEdgeId)

                outputEdgeToStreetEdges[currOutputEdgeId] ??= []
                outputEdgeToStreetEdges[currOutputEdgeId].push(currStreetEdgeId)
            }
        }


        if (edge.cluster_id == null) {
            //console.warn("edge without cluster_id: ", edge.id)
            continue
        }
        const currClusterId: string = String(edge.cluster_id)

        if (edge.id in houseConnectionSegments) {

            for (const [buildId, streetEdgeIds] of Object.entries(houseConnectionSegments[edge.id])) {

                if (buildId in buildingToMergedBuilding) {

                    const currMergedBuildingId: string = buildingToMergedBuilding[buildId];

                    for (const streetEdgeId of streetEdgeIds) {

                        const currStreetEdgeId: string = String(streetEdgeId)

                        streetEdgeToOutput[currStreetEdgeId] ??= new Set<string>()
                        streetEdgeToOutput[currStreetEdgeId].add(currOutputEdgeId)

                        outputEdgeToStreetEdges[currOutputEdgeId] ??= []
                        outputEdgeToStreetEdges[currOutputEdgeId].push(currStreetEdgeId)

                        mergedBuildingToStreetEdge[currMergedBuildingId] ??= []
                        mergedBuildingToStreetEdge[currMergedBuildingId].push(currStreetEdgeId)

                        clusterToStreetEdge[currClusterId] ??= []
                        clusterToStreetEdge[currClusterId].push(currStreetEdgeId)
                    }

                } else {
                    console.warn("unknown buildingId: ", buildId)
                }
            }
        }
    }

    // Since the same street edge can be used by multiple outputEdges (shared because they are aggregated into streets)
    // we collect them with a set and correctly map the many-to-many relation here
    const newStreetEdgeToOutput: StreetToOutputEdgeMap = Object.fromEntries(
        Object.entries(streetEdgeToOutput).map(([key, set]) => {
                return [key, Array.from(set)]
            }
        )
    )


    //console.log(mergedBuildingToStreetEdge);
    //console.log(clusterToStreetEdge);

    //console.log(newStreetEdgeToOutput)
    //console.log("output to street:", outputEdgeToStreetEdges)

    return {
        "street": newStreetEdgeToOutput,
        "output": outputEdgeToStreetEdges,
        "cluster": clusterToStreetEdge,
        "merged": mergedBuildingToStreetEdge
    }
}


