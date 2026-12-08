import React, {useContext, useEffect, useMemo, useState} from "react";
import {TimeLogger} from "../logging/time-logger.ts";
import {getDnCatalog, getNetworkParams,} from "../api-handler/optimization-data-requests.ts";
import {DNCatalog, NetworkParams,} from "../api-handler/optimization-data-types.ts";
import {currentData, DataStatus, resolveStatus,} from "./data-helper.ts";


export type StaticDataPayload = {
    initialNetworkParams: NetworkParams;
    dnCatalog: DNCatalog;
    // the retrofit houses are per quarter, see RetrofitDataContext
}

interface StaticDataContextProps extends StaticDataPayload {
    // Flag to sync all the data loading in the beginning
    staticDataStatus: DataStatus;
}

const EMPTY_STATIC_DATA_PAYLOAD: StaticDataPayload = Object.freeze({
    initialNetworkParams: Object.freeze({} as NetworkParams),
    dnCatalog: Object.freeze({} as DNCatalog),
})


const StaticDataContextManager = React.createContext<StaticDataContextProps | undefined>(undefined);

// Custom hook for easy access
export const useStaticDataContext = () => {
    const context = useContext(StaticDataContextManager);
    if (!context) {
        throw new Error("useStaticDataContext must be used within a DataProvider");
    }
    return context;
};

export const StaticDataProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {

    const staticDataKey = "StaticData" // seems redundant, but maybe we need to invalidate this in the future!

    // store as one combined, keyed data state
    const [keyedStore, setKeyedStore] = useState<{ key: string, data: StaticDataPayload } | null>(null);

    // Tracking Failure states
    const [failed, setFailed] = useState<string | null>(null);

    useEffect(() => {
        if (staticDataKey === null) return;
        setFailed(prev => (prev === staticDataKey ? null : prev));
        let cancelled = false;

        (async () => {
            const timeLogger = new TimeLogger();
            try {
                console.log("[Static Data Provider] fetching data…");
                const [newNetworkParams, newDNCatalog] = await Promise.all([
                    getNetworkParams(),
                    getDnCatalog(),
                ]);
                timeLogger.log("[Static Data Provider] fetching time")

                if (cancelled) return;

                setKeyedStore({
                    key: staticDataKey,
                    data: {
                        initialNetworkParams: newNetworkParams,
                        dnCatalog: newDNCatalog,
                    }
                })

                timeLogger.log("[Static Data Provider] Finished Processing!")

            } catch (error) {
                if (cancelled) return;
                setFailed(staticDataKey)
                console.error("[Static Data Provider] Error loading data:", error);
            }
        })()// define function and call it immediately

        return () => {
            cancelled = true;
        };
    }, [staticDataKey]);

    const currStatus: DataStatus = resolveStatus(staticDataKey, keyedStore, failed);
    const currData = currentData(staticDataKey, keyedStore);

    const value = useMemo(() => ({
        ...(currData ?? EMPTY_STATIC_DATA_PAYLOAD),
        staticDataStatus: currStatus,
    }), [currData, currStatus]);

    return (
        <StaticDataContextManager.Provider value={value}>
            {children}
        </StaticDataContextManager.Provider>
    );
};

