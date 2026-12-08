import {DataStatus} from "../../../../../global-data-handler/data-helper.ts";
import React, {useMemo} from "react";
import {useBuildingDataContext} from "../../../../../global-data-handler/BuildingDataContext.tsx";
import {useScenarioState} from "../scenario-context/ScenarioContextManager.tsx";
import {useDataMappingContext} from "./DataMappingContextManager.tsx";
import {ClusterContentLookup, simplifyTechnologyShare} from "./data-info-content-helper.ts";
import {ScenarioOption, ScenarioStatus} from "../scenario-context/scenario-types.ts";
import {IconKey, IconProps} from "../../../map-vis/data-badge-builder/icons/icon-helper.ts";
import {useScenarioParameterState} from "../parameter-context/ScenarioParameterContext.tsx";


interface DataInfoContentViewContextProps {
    // TODO: add Bourough/City/Kommune specific data, but that is loaded once from the static data handler

    // Cluster stuff, scenario dependent, also changes heavily frequent in edit mode
    clusterContentLookup: ClusterContentLookup;
    scenarioContentStatus: DataStatus;
}

const EMPTY_CLUSTER_CONTENT: ClusterContentLookup = Object.freeze({})


const DataInfoContentContext = React.createContext<DataInfoContentViewContextProps | undefined>(undefined);

export const useDataInfoContentContext = () => {
    const context = React.useContext(DataInfoContentContext);
    if (!context) {
        throw new Error("useDataInfoContentContext must be used within a DataInfoContentProvider");
    }
    return context;
};


/**
 * This context provider prepares data to be displayed in tooltips or badges, etc.
 * it should only ever react to changes in scope and scenario, but otherwise deliver mainly BaseDisplayText.
 * Stuff with higher frequency changes, like edit mode sliders etc. should not be handled this globally,
 * they should instead be dependencies in the leave-most component possible so the re-renders are limited to there.
 */
export const DataInfoContentProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {
    const {buildingDataStatus,} = useBuildingDataContext();
    const {dataMappingStatus, clusterToMergedBuilding, clusterCentroids} = useDataMappingContext();
    const {scenarioStatus, selectedScenarioOption, inputScenario, selectedOutput} = useScenarioState();
    const {customEditing, userInput} = useScenarioParameterState();

    const baseReady = buildingDataStatus === DataStatus.ready
        && dataMappingStatus === DataStatus.ready;

    const inputScenarioReady: boolean = baseReady
        && scenarioStatus[ScenarioOption.input] === ScenarioStatus.ready
        && inputScenario !== null

    const outputScenarioReady: boolean = baseReady
        && scenarioStatus[selectedScenarioOption] === ScenarioStatus.ready
        && selectedOutput !== null // case against selectedScenario being input...

    const editModeReady: boolean = baseReady
        && customEditing.active

    const inputScenarioClusterContentLookup: ClusterContentLookup | null = useMemo(() => {

        // Thanks, TypeScript, for this nice resolution
        if (!inputScenarioReady || inputScenario === null) return null;
        const newLookup: ClusterContentLookup = {}

        for (const cluster of inputScenario.clusters) {
            const clusterId: string = String(cluster.id)
            const centroid = clusterCentroids[clusterId]

            if (centroid === undefined) {
                continue;
            }

            newLookup[clusterId] = {
                title: clusterId,
                text: [
                    {label: "clusterId", value: clusterId},
                    {label: "#Consumers", value: String(cluster.consumers_per_cluster)}
                ],
                icons: [ // no per-cluster fossil split is known, so we just add the icons
                    {
                        iconKey: IconKey.OilHeating,
                    },
                    {
                        iconKey: IconKey.GasHeating,
                    }
                ],
                targetCoord: {
                    longitude: centroid[0], // GeoJSON is flipped here, so we start with longitude
                    latitude: centroid[1],
                }
            }
        }
        return newLookup;
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [inputScenarioReady, selectedScenarioOption]); // triggers exactly once per quarter

    const outputScenarioClusterContentLookup: ClusterContentLookup | null = useMemo(() => {

        // Thanks, TypeScript, for this nice resolution
        if (!outputScenarioReady || selectedOutput === null) return null;
        const newLookup: ClusterContentLookup = {}

        for (const cluster of selectedOutput.clusters) {
            const clusterId: string = String(cluster.id)
            const centroid = clusterCentroids[clusterId]

            if (centroid === undefined) {
                continue;
            }

            const biggerHpShare: boolean = cluster.t.hp > cluster.t.dh
            const techShare = simplifyTechnologyShare(
                cluster.t[biggerHpShare ? "hp" : "dh"], biggerHpShare
            )

            const icons: IconProps[] = [];
            for (const [shareType, value] of Object.entries(techShare)) {
                if (value <= 0) continue

                icons.push({
                    iconKey: shareType === "hpShare" ? IconKey.HeatPump : IconKey.DistrictHeat,
                    value: value,
                })
            }

            newLookup[clusterId] = {
                title: clusterId,
                text: [
                    {label: "clusterId", value: clusterId},
                    {label: "#Merged-Buildings", value: String(clusterToMergedBuilding[clusterId].length)}
                ],
                icons,
                targetCoord: {
                    longitude: centroid[0], // same as above
                    latitude: centroid[1],
                }
            }
        }
        return newLookup;
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [outputScenarioReady, selectedScenarioOption]); // triggers exactly once per quarter


    // unfortunately this is a hot path because the slider updates userInput multiple times per second, so careful!
    const editModeClusterContentLookup: ClusterContentLookup | null = useMemo(() => {
        if (!editModeReady) return null;

        const newLookup: ClusterContentLookup = {}

        for (const [clusterId, centroid] of Object.entries(clusterCentroids)) {

            // guaranteed by construction of centroids, using String(clusterId) internally
            const clusterOverride = userInput.cluster.find(c => c.id === parseInt(clusterId));
            const newHpShare: number = clusterOverride?.t?.hp ?? userInput.t?.hp ?? -1 // means open to optimize freely
            const techShare = simplifyTechnologyShare(newHpShare, true)

            const icons: IconProps[] = [];
            for (const [shareType, value] of Object.entries(techShare)) {
                icons.push({
                    iconKey: shareType === "hpShare" ? IconKey.HeatPump : IconKey.DistrictHeat,
                    value: value,
                })
            }

            newLookup[clusterId] = {
                title: clusterId,
                text: [
                    {label: "clusterId", value: clusterId},
                ],
                icons,
                targetCoord: {
                    longitude: centroid[0], // GeoJSON is flipped here, so we start with longitude
                    latitude: centroid[1],
                }
            }
        }
        //console.log("custom_edit")

        return newLookup
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [editModeReady, userInput]); // here we react to every little change making this costly!


    // select not on null but on the selected mode, the null check is the work of the status
    const currClusterContent =
        selectedScenarioOption === ScenarioOption.input ? inputScenarioClusterContentLookup :
            customEditing.active ? editModeClusterContentLookup :
                outputScenarioClusterContentLookup


    const scenarioContentStatus = currClusterContent === null ? DataStatus.pending : DataStatus.ready;
    //const topLevelContentStatus     // separate status for non-scenario-dependent/ higher level static data

    const value = useMemo(
        () => (
            {
                clusterContentLookup: currClusterContent ?? EMPTY_CLUSTER_CONTENT,
                scenarioContentStatus
            }),
        [currClusterContent, scenarioContentStatus],
    );

    return (
        <DataInfoContentContext.Provider value={value}>
            {children}
        </DataInfoContentContext.Provider>
    );
};