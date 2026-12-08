import {DrillTo, ScopeLevel} from "../../../../../global-data-handler/semantic-scope/scope-levels.ts";
import {layerInteraction} from "../../style-helper/map-interaction-types.ts";
import {FlyToType} from "../../../contexts/camera/camera-helper.ts";
import {CentroidLookup} from "../../../contexts/data/derived/data-mapping-helper.ts";


const ClusterClickIntent = {
    None: 'none',
    enterCluster: 'enterCluster',
    swapCluster: 'swapCluster',
} as const;

type ClusterClickIntent = (typeof ClusterClickIntent)[keyof typeof ClusterClickIntent];

/** Entails functions or maps */
export type ClusterClickInteractionBindings = {
    intent: ClusterClickIntent;
    centroidLookup: CentroidLookup;
    drillTo: DrillTo;
    flyTo: FlyToType;
};

export function getClusterClickIntent(scopeLevel: ScopeLevel): ClusterClickIntent {
    switch (scopeLevel) {
        case ScopeLevel.ClusterOverview:
            return ClusterClickIntent.enterCluster;
        case ScopeLevel.SingleCluster:                              // Fallthrough
        case ScopeLevel.SingleBuilding:
            return ClusterClickIntent.swapCluster;
        default:
            return ClusterClickIntent.None;
    }
}


export function cameraMoveToCluster(
    clusterId: string,
    drillTo: DrillTo,
    flyTo: FlyToType,
    latitude?: number,
    longitude?: number,
): void {
    drillTo(ScopeLevel.SingleCluster, clusterId);
    // entering frames the cluster; a lateral swap keeps the current zoom
    if (latitude !== undefined && longitude !== undefined) {
        flyTo({
            longitude,
            latitude,
            level: ScopeLevel.SingleCluster, // camera adapts the zoom to the map width
        });
    }

}


export function bindClusterClickInteraction(
    deps: ClusterClickInteractionBindings,
): layerInteraction {
    if (deps.intent === ClusterClickIntent.None) return {pickable: false};
    return {
        pickable: true,
        onClickId: (_layerId, clusterId) => {
            // coord positions are flipped in GeoJson, so we start with longitude
            const [longitude, latitude] = deps.centroidLookup[clusterId];
            //console.log(clusterId, centroid);

            cameraMoveToCluster(clusterId, deps.drillTo, deps.flyTo, latitude, longitude);

        },
    };
}