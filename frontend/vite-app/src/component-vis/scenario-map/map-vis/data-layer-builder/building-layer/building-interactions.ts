import {DrillTo, ScopeLevel} from "../../../../../global-data-handler/semantic-scope/scope-levels.ts";
import {layerInteraction} from "../../style-helper/map-interaction-types.ts";
import {FlyToType} from "../../../contexts/camera/camera-helper.ts";
import {CentroidLookup} from "../../../contexts/data/derived/data-mapping-helper.ts";
import {cameraMoveToCluster} from "../cluster-layer/cluster-interactions.ts";


const BuildingClickIntent = {
    None: 'none',
    enterBuilding: 'enterBuilding',
    swapBuilding: 'swapBuilding',
    relayToCluster: 'relayToCluster',
} as const;

type BuildingClickIntent = (typeof BuildingClickIntent)[keyof typeof BuildingClickIntent];

export type ClusterBindingAddOn = {
    centroidLookup: CentroidLookup;
}

/** Entails functions or maps */
export type BuildingClickInteractionBindings = {
    intent: BuildingClickIntent;
    centroidLookup: CentroidLookup;
    clusterLookup: ClusterBindingAddOn;
    drillTo: DrillTo;
    flyTo: FlyToType;
};

// this gives us a map of intentions, but also limits when the polygon is pickable!
export function getBuildingClickIntent(
    scopeLevel: ScopeLevel,
    isEditMode: boolean,
    isHoveredBuildingInSelectedCluster: boolean): BuildingClickIntent {

    switch (scopeLevel) {
        case ScopeLevel.SingleCluster:
            if (!isEditMode && isHoveredBuildingInSelectedCluster) {
                // prevent entering single buildings in edit mode and only if we are in the selected cluster
                return BuildingClickIntent.enterBuilding;
            }
            return BuildingClickIntent.relayToCluster;
        case ScopeLevel.SingleBuilding:
            if (isHoveredBuildingInSelectedCluster) {
                return BuildingClickIntent.swapBuilding;
            }
            return BuildingClickIntent.relayToCluster;
        case ScopeLevel.ClusterOverview: // Fallthrough
        default:
            return BuildingClickIntent.None;
    }
}


export function cameraMoveToBuilding(
    buildingId: string,
    drillTo: DrillTo,
    flyTo: FlyToType,
    latitude?: number,
    longitude?: number,
): void {
    drillTo(ScopeLevel.SingleBuilding, buildingId);
    // entering frames the cluster; a lateral swap keeps the current zoom
    if (latitude !== undefined && longitude !== undefined) {
        flyTo({
            longitude,
            latitude,
            level: ScopeLevel.SingleBuilding, // camera adapts the zoom to the map width
        });
    }

}


export function bindBuildingClickInteraction(
    deps: BuildingClickInteractionBindings,
    clusterClickTargetId: string | null
): layerInteraction {
    // here we dynamically (based on scope) determine if we make the layer pickable
    if (deps.intent === BuildingClickIntent.None) return {pickable: false};


    if (deps.intent === BuildingClickIntent.relayToCluster) return {
        pickable: true,
        onClickId: (_layerId, _buildingId) => {
            if (clusterClickTargetId !== null) {
                // coord positions are flipped in GeoJson, so we start with longitude
                const [longitude, latitude] = deps.clusterLookup.centroidLookup[clusterClickTargetId];
                //console.log(clusterId, centroid);

                cameraMoveToCluster(clusterClickTargetId, deps.drillTo, deps.flyTo, latitude, longitude);
            }
        },
    }

    return {
        pickable: true,
        onClickId: (_layerId, buildingId) => {
            // coord positions are flipped in GeoJson, so we start with longitude
            const [longitude, latitude] = deps.centroidLookup[buildingId];
            //console.log(clusterId, centroid);

            cameraMoveToBuilding(buildingId, deps.drillTo, deps.flyTo, latitude, longitude);

        },
    };
}