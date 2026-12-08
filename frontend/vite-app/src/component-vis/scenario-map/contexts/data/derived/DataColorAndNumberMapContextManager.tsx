import {DataStatus} from "../../../../../global-data-handler/data-helper.ts";
import React, {useMemo, useReducer} from "react";
import {useBuildingDataContext} from "../../../../../global-data-handler/BuildingDataContext.tsx";
import {useScenarioState} from "../scenario-context/ScenarioContextManager.tsx";
import {useDataMappingContext} from "./DataMappingContextManager.tsx";
import {CLUSTER_SOURCE_OPTION, ScenarioOption, ScenarioStatus} from "../scenario-context/scenario-types.ts";
import {ColorMap, ColorMapLookup, NumberMap, NumberMapLookup} from "../../../map-vis/style-helper/map-style-types.ts";
import {useScenarioParameterState} from "../parameter-context/ScenarioParameterContext.tsx";
import {Color} from "@deck.gl/core";
import {getRetrofitColor, getRetrofitProgressColor} from "../../../../helper/display-helper.ts";
import {EDGE_DH_COLOR_RGB, EDGE_ELEC_COLOR_RGB, TRANSPARENT_COLOR_RGB} from "../../../../helper/color-helper.ts";


// TODO: simplify this, just give them the map from clusterId -> Color, that also allows fro transparency adaption on the spot!
interface DataColorAndNumberMapViewContextProps {

    inputColorMaps: ColorMapLookup;

    // scenario dependent color maps
    outputColorMaps: ColorMapLookup;

    editModeColorMaps: ColorMapLookup;

    outputNumberMaps: NumberMapLookup;

    // manual trigger for fast and slow changes
    ColorAndNumberMapVersion: number;
}

const EMPTY_COLOR_LOOKUP: ColorMapLookup = Object.freeze({})
const EMPTY_NUMBER_LOOKUP: NumberMapLookup = Object.freeze({})


const DataColorAndNumberMapContext = React.createContext<DataColorAndNumberMapViewContextProps | undefined>(undefined);

export const useDataColorAndNumberMapContext = () => {
    const context = React.useContext(DataColorAndNumberMapContext);
    if (!context) {
        throw new Error("useDataColorMapContext must be used within a DataColorMapProvider");
    }
    return context;
};


/**
 * This context provider prepares color maps for scenario-based coloring of clusters and individual buildings
 */
export const DataColorAndNumberMapProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {
    const {buildingDataStatus} = useBuildingDataContext();
    const {dataMappingStatus, clusterToMergedBuilding, outputEdgeToStreetEdge} = useDataMappingContext();
    const {
        scenarioStatus,
        selectedScenarioOption,
        selectedOutput,
        inputScenario,
        baseClusterScenario
    } = useScenarioState();
    const {customEditing, userInput} = useScenarioParameterState();

    // bound it for legibility, we will never get 100 updates per frame exactly
    const [ColorAndNumberMapVersion, bumpVersion] = useReducer(n => (n + 1) % 100, 0);
    // this is mainly for very fast changes like in edit mode, but gets triggered by all for consistency

    const baseReady = scenarioStatus[CLUSTER_SOURCE_OPTION] === ScenarioStatus.ready
        && buildingDataStatus === DataStatus.ready
        && dataMappingStatus === DataStatus.ready;

    const inputScenarioReady: boolean = baseReady
        && scenarioStatus[ScenarioOption.input] === ScenarioStatus.ready
        && inputScenario !== null

    const outputScenarioReady: boolean = baseReady
        && scenarioStatus[selectedScenarioOption] === ScenarioStatus.ready
        && selectedOutput !== null // case against selectedScenario being input...

    const editModeReady: boolean = baseReady
        && baseClusterScenario !== null
        && customEditing.active


    // TODO: there is no sensible cluster based input scenario mapping, we only have individual buildings
    //  Maybe average over all the buildings that have some energy consumption?
    // const inputScenarioClusterContentLookup: ColorForIdLookup | null = useMemo(() => {
    //
    //     // Thanks, TypeScript, for this nice resolution
    //     if (!inputScenarioReady || inputScenario === null) return null;
    //
    //     const byId: [string, Color] = new Map(inputScenario.clusters.map((cluster) => {
    //         const clusterId: string = String(cluster.id)
    //         cluster.conspt_h_gwh_pa
    //         return [clusterId, FALLBACK_COLOR_RGB];
    //     }));
    //
    //
    //     return newLookup;
    //     // eslint-disable-next-line react-hooks/exhaustive-deps
    // }, [inputScenarioReady]); // triggers exactly once per quarter

    const outputClusterRetrofitProgress: ColorMap | null = useMemo(() => {

        // Thanks, TypeScript, for this nice resolution
        if (!outputScenarioReady || selectedOutput === null) return null;

        const newColorMap: Record<string, Color> = Object.fromEntries(
            selectedOutput.clusters.map((cluster) => {
                return [String(cluster.id), getRetrofitProgressColor(cluster.x_retro)];
            })
        );
        bumpVersion()
        return newColorMap
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [outputScenarioReady, selectedScenarioOption, selectedOutput]);


    const inputBuildingHeatDemand: ColorMap | null = useMemo(() => {

        // Thanks, TypeScript, for this nice resolution
        if (!inputScenarioReady || inputScenario === null) return null;

        const newColorMap: Record<string, Color> = {}
        for (const mergedBuilding of inputScenario.buildings) {
            newColorMap[String(mergedBuilding.id)] = getRetrofitColor(mergedBuilding.conspt_h_kwh_per_sqm);
        }
        bumpVersion()
        return newColorMap

    }, [inputScenarioReady, inputScenario])


    const outputBuildingHeatDemand: ColorMap | null = useMemo(() => {

        // Thanks, TypeScript, for this nice resolution
        if (!outputScenarioReady || selectedOutput === null) return null;

        const newColorMap: Record<string, Color> = {}
        for (const mergedBuilding of selectedOutput.buildings) {
            newColorMap[String(mergedBuilding.id)] = getRetrofitColor(mergedBuilding.conspt_h_kwh_per_sqm);
        }
        bumpVersion()
        return newColorMap
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [outputScenarioReady, selectedScenarioOption, selectedOutput]) // force trigger in scenario change!

    const outputBuildingRetrofitProgress: ColorMap | null = useMemo(() => {

        // Thanks, TypeScript, for this nice resolution
        if (!outputScenarioReady || selectedOutput === null) return null;

        const newColorMap: Record<string, Color> = {}
        for (const cluster of selectedOutput.clusters) {

            const clusterColor: Color = getRetrofitProgressColor(cluster.x_retro)

            for (const mergedBuildingId of clusterToMergedBuilding[String(cluster.id)]) {
                newColorMap[mergedBuildingId] = clusterColor;
            }
        }
        bumpVersion()
        return newColorMap

        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [outputScenarioReady, selectedScenarioOption, selectedOutput])


    const [elecCarrierEdgeColor, dhCarrierEdgeColor]: [ColorMap, ColorMap] | [null, null] = useMemo(() => {

        if (!outputScenarioReady || selectedOutput === null) return [null, null];

        const elecColorMap: Record<string, Color> = {}
        const dhColorMap: Record<string, Color> = {}

        for (const outputEdge of selectedOutput.edges) {

            const [parallelElec, parallelDh] = [outputEdge.epar.elec, outputEdge.epar.dh]

            for (const streetEdgeId of outputEdgeToStreetEdge[String(outputEdge.id)]) {

                // if at least any of the two use this edge segment in the solution
                elecColorMap[streetEdgeId] = parallelElec >= 1 ? EDGE_ELEC_COLOR_RGB : TRANSPARENT_COLOR_RGB;
                dhColorMap[streetEdgeId] = parallelDh >= 1 ? EDGE_DH_COLOR_RGB : TRANSPARENT_COLOR_RGB;
            }
        }
        bumpVersion()
        return [elecColorMap, dhColorMap]

        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [outputScenarioReady, selectedScenarioOption, outputEdgeToStreetEdge, selectedOutput])


    const [baseEdgeThickness, elecEdgeThickness, dhEdgeThickness]: [NumberMap, NumberMap, NumberMap] | [null, null, null] = useMemo(() => {

        if (!outputScenarioReady || selectedOutput === null) return [null, null, null];

        const defaultNumberMap: Record<string, number> = {}
        const elecNumberMap: Record<string, number> = {}
        const dhNumberMap: Record<string, number> = {}

        for (const outputEdge of selectedOutput.edges) {

            const [parallelElec, parallelDh] = [outputEdge.epar.elec, outputEdge.epar.dh]

            for (const streetEdgeId of outputEdgeToStreetEdge[String(outputEdge.id)]) {

                // if at least any of the two use this edge segment in the solution
                defaultNumberMap[streetEdgeId] = (parallelElec >= 1 || parallelDh >= 1) ? 1 : 0;
                elecNumberMap[streetEdgeId] = parallelElec;
                dhNumberMap[streetEdgeId] = parallelDh;
            }
        }
        bumpVersion()
        return [defaultNumberMap, elecNumberMap, dhNumberMap]

        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [outputScenarioReady, selectedScenarioOption, outputEdgeToStreetEdge, selectedOutput])


    // unfortunately this is a hot path because the slider updates userInput multiple times per second, so careful!
    const editModeClusterRetrofitLowerBound: ColorMap | null = useMemo(() => {

        if (!editModeReady || baseClusterScenario === null) return null;

        // use map since we expect only a handful of entries here, so it's way faster than find()
        const clusterLowerBoundLookupMap: Map<number, number | undefined> = new Map(userInput.cluster.map((cluster) => {
                return [cluster.id, cluster.x_retro_lb];
            })
        );

        const newColorMap: Record<string, Color> = Object.fromEntries(
            // guarantee to hit every clusterId as UserInput only has changes!
            baseClusterScenario.clusters.map((cluster) => {
                const currX_Retro = clusterLowerBoundLookupMap.get(cluster.id) ?? userInput.x_retro_lb
                return [String(cluster.id), getRetrofitProgressColor(currX_Retro)];
            })
        );
        bumpVersion()
        return newColorMap

        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [editModeReady, userInput]); // here we react to every little change making this costly!


    const editModeBuildingRetrofitLowerBound: ColorMap | null = useMemo(() => {

        // take the established ColorMap so we don't unnecessarily recalculate the color all the time
        if (!inputScenarioReady || inputScenario === null || editModeClusterRetrofitLowerBound === null) return null;

        // this basically boils down to a lookup with an object creation
        const newColorMap: Record<string, Color> = {}
        for (const mergedBuilding of inputScenario.buildings) {
            newColorMap[String(mergedBuilding.id)] = editModeClusterRetrofitLowerBound[mergedBuilding.cluster_id];
        }
        bumpVersion()
        return newColorMap
    }, [editModeClusterRetrofitLowerBound, inputScenarioReady, inputScenario])


    // TODO: map these to their respective encoding types "MapDataColorEncodingType" and "NetworkCarrierType"

    const outputColorMaps: ColorMapLookup = useMemo(() => {
        if (outputClusterRetrofitProgress === null
            || outputBuildingRetrofitProgress === null
            || outputBuildingHeatDemand === null
            || elecCarrierEdgeColor === null
            || dhCarrierEdgeColor === null
        ) {
            return EMPTY_COLOR_LOOKUP
        }
        return {
            "retrofitProgressCluster": outputClusterRetrofitProgress,
            "retrofitProgressBuilding": outputBuildingRetrofitProgress,
            "heatDemandBuilding": outputBuildingHeatDemand,
            "elecCarrierEdgeColor": elecCarrierEdgeColor,
            "dhCarrierEdgeColor": dhCarrierEdgeColor,

        }
    }, [outputClusterRetrofitProgress, outputBuildingHeatDemand, outputBuildingRetrofitProgress, elecCarrierEdgeColor, dhCarrierEdgeColor])

    const outputNumberMaps: NumberMapLookup = useMemo(() => {
        if (baseEdgeThickness === null
            || elecEdgeThickness === null
            || dhEdgeThickness === null) {
            return EMPTY_NUMBER_LOOKUP
        }
        return {
            "baseEdgeThickness": baseEdgeThickness,
            "elecEdgeThickness": elecEdgeThickness,
            "dhEdgeThickness": dhEdgeThickness,

        }
    }, [baseEdgeThickness, elecEdgeThickness, dhEdgeThickness])

    const inputColorMaps: ColorMapLookup = useMemo(() => {
        if (inputBuildingHeatDemand === null) {
            return EMPTY_COLOR_LOOKUP
        }
        return {
            "heatDemandBuilding": inputBuildingHeatDemand,
        }
    }, [inputBuildingHeatDemand])

    const editModeColorMaps: ColorMapLookup = useMemo(() => {
        if (editModeClusterRetrofitLowerBound === null || editModeBuildingRetrofitLowerBound === null) {
            return EMPTY_COLOR_LOOKUP
        }
        return {
            "retrofitLowerBoundCluster": editModeClusterRetrofitLowerBound,
            "retrofitLowerBoundBuilding": editModeBuildingRetrofitLowerBound
        }
    }, [editModeClusterRetrofitLowerBound, editModeBuildingRetrofitLowerBound])


    const value = useMemo(
        () => (
            {
                outputColorMaps,
                inputColorMaps,
                editModeColorMaps,
                outputNumberMaps,
                ColorAndNumberMapVersion
            }),
        [
            outputColorMaps,
            inputColorMaps,
            editModeColorMaps,
            outputNumberMaps,
            ColorAndNumberMapVersion
        ],
    );

    return (
        <DataColorAndNumberMapContext.Provider value={value}>
            {children}
        </DataColorAndNumberMapContext.Provider>
    );
};