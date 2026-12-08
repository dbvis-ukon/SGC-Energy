import React, {useEffect, useMemo, useState} from "react";
import {IndexedBuildingData, IndexedPlotData} from "../api-handler/backend-data-types.ts";
import {MergedBuildingLookup} from "../api-handler/optimization-data-types.ts";
import {currentData, DataStatus, makeIndexable, resolveStatus} from "./data-helper.ts";

import {isScopeAtLeast, ScopeLevel} from "./semantic-scope/scope-levels.ts";
import {TimeLogger} from "../logging/time-logger.ts";
import {getBuildingLookup, getPlotData} from "../api-handler/optimization-data-requests.ts";
import {useScopeState} from "./semantic-scope/SemanticScopeContextManager.tsx";


export type BuildingDataPayload = {
    plots: IndexedPlotData;
    buildings: IndexedBuildingData;
    mergedBuildingLookup: MergedBuildingLookup;
};

interface BuildingDataContextProps extends BuildingDataPayload {
    buildingDataStatus: DataStatus;
}

// Stable references so memos behave
const EMPTY_BUILDING_DATA_PAYLOAD: BuildingDataPayload = Object.freeze({
    plots: Object.freeze({}),
    buildings: Object.freeze({}),
    mergedBuildingLookup: Object.freeze({}),
});

const BuildingDataContext = React.createContext<BuildingDataContextProps | undefined>(undefined);

export const useBuildingDataContext = () => {
    const context = React.useContext(BuildingDataContext);
    if (!context) {
        throw new Error("useBuildingDataContext must be used within a BuildingDataProvider");
    }
    return context;
};

export const BuildingDataProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {

    const {scope} = useScopeState();
    // check every render as reacting to scope is too slow
    const currQuarterId: string | null = isScopeAtLeast(scope, ScopeLevel.ClusterOverview) ? scope.quarterId : null;

    // store as one combined, keyed data state
    const [keyedStore, setKeyedStore] = useState<{ key: string, data: BuildingDataPayload } | null>(null);

    // Tracking Failure states
    const [failed, setFailed] = useState<string | null>(null);


    useEffect(() => {
        if (currQuarterId === null) return;
        setFailed(prev => (prev === currQuarterId ? null : prev));
        let cancelled = false;

        (async () => {
            const timeLogger = new TimeLogger();
            try {
                console.log("[Building Data Provider] fetching data…");
                const [newPlotData, newBuildingLookup] = await Promise.all([
                    getPlotData(currQuarterId),
                    getBuildingLookup(currQuarterId),
                ]);
                timeLogger.log("[Building Data Provider] fetching time")

                if (cancelled) return;

                setKeyedStore({
                    key: currQuarterId,
                    data: {
                        plots: makeIndexable(newPlotData.plots, "id"),
                        buildings: makeIndexable(newPlotData.buildings, "id"),
                        mergedBuildingLookup: newBuildingLookup
                    }
                })

                //console.log(newPlotData.buildings)

                timeLogger.log("[Building Data Provider] Finished Processing!")

            } catch (error) {
                if (cancelled) return;
                setFailed(currQuarterId)
                console.error("[Building Data Provider] Error loading data:", error);
            }
        })()// define function and call it immediately

        return () => {
            cancelled = true;
        };
    }, [currQuarterId]);

    const currStatus: DataStatus = resolveStatus(currQuarterId, keyedStore, failed);
    const currData = currentData(currQuarterId, keyedStore);

    const value = useMemo(() => ({
        ...(currData ?? EMPTY_BUILDING_DATA_PAYLOAD),
        buildingDataStatus: currStatus,
    }), [currData, currStatus]);


    return (
        <BuildingDataContext.Provider value={value}>
            {children}
        </BuildingDataContext.Provider>
    );
};
