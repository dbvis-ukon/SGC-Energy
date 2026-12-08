import React, {useContext, useEffect, useMemo, useState} from "react";
import {getFeatureFlags, setScenarioLockForRequests} from "../api-handler/optimization-data-requests.ts";


// Only in the local vite dev server (import.meta.env.DEV), never in the built k8s image
const IS_DEV_BUILD: boolean = import.meta.env.DEV;

interface FeatureFlagState {
    // Effective lock the UI follows: true while unknown, on fetch error, when opt is locked or the dev preview is on
    scenarioLocked: boolean;
    // What opt reported: null while loading or when the request failed
    serverScenarioLock: boolean | null;
    // Dev only: preview the locked (main) UI locally without touching opt, resets on reload
    isDevBuild: boolean;
    devPreviewLock: boolean;
    setDevPreviewLock: (enabled: boolean) => void;
}

const FeatureFlagContext = React.createContext<FeatureFlagState | undefined>(undefined);

export const useFeatureFlags = () => {
    const context = useContext(FeatureFlagContext);
    if (!context) {
        throw new Error("useFeatureFlags must be used within a FeatureFlagProvider");
    }
    return context;
};

export const FeatureFlagProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {
    const [serverScenarioLock, setServerScenarioLock] = useState<boolean | null>(null);
    const [devPreviewLock, setDevPreviewLock] = useState<boolean>(false);

    useEffect(() => {
        let cancelled = false;
        (async () => {
            try {
                const flags = await getFeatureFlags();
                if (!cancelled) setServerScenarioLock(flags.scenario_lock);
            } catch (error) {
                // fail closed: keep the lock when opt can't tell us otherwise
                console.error("[FeatureFlags] fetching flags failed, keeping custom scenarios locked:", error);
            }
        })();
        return () => {
            cancelled = true;
        };
    }, []);

    const scenarioLocked = serverScenarioLock !== false || (IS_DEV_BUILD && devPreviewLock);

    // keep the request-level guard in sync with what the UI shows
    useEffect(() => {
        setScenarioLockForRequests(scenarioLocked);
    }, [scenarioLocked]);

    const state = useMemo((): FeatureFlagState => ({
        scenarioLocked, serverScenarioLock, isDevBuild: IS_DEV_BUILD, devPreviewLock, setDevPreviewLock,
    }), [scenarioLocked, serverScenarioLock, devPreviewLock]);

    return (
        <FeatureFlagContext.Provider value={state}>
            {children}
        </FeatureFlagContext.Provider>
    );
};
