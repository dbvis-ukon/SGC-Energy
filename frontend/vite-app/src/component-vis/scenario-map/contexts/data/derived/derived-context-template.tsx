import React, {useMemo} from "react";

import {ScenarioStatus} from "../scenario-context/scenario-types.ts";
import {DataStatus} from "../../../../../global-data-handler/data-helper.ts";
import {useScenarioState} from "../scenario-context/ScenarioContextManager.tsx";
import {useBuildingDataContext} from "../../../../../global-data-handler/BuildingDataContext.tsx";


export type ContextTemplatePayload = {
    testObject: { [key: string]: string };
};

interface ContextTemplateContextProps extends ContextTemplatePayload {
    contextTemplateStatus: DataStatus;
}

// Stable references so memos behave
const EMPTY_TEMPLATE_PAYLOAD: ContextTemplatePayload = Object.freeze({
    testObject: Object.freeze({}),
});

const ContextTemplateContext = React.createContext<ContextTemplateContextProps | undefined>(undefined);

export const useContextTemplateContext = () => {
    const context = React.useContext(ContextTemplateContext);
    if (!context) {
        throw new Error("useContextTemplateContext must be used within a ContextTemplateProvider");
    }
    return context;
};

export const ContextTemplateProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {

    const {selectedScenarioOption, scenarioStatus} = useScenarioState();
    const {buildingDataStatus} = useBuildingDataContext();

    // the conjunction, done once
    const scenarioReady = scenarioStatus[selectedScenarioOption] === ScenarioStatus.ready
    const inputsReady = scenarioReady && buildingDataStatus === DataStatus.ready;

    // key identifies what the mapping was computed from
    const targetKey = inputsReady ? selectedScenarioOption : null;

    const testObject = useMemo(() => {
        if (targetKey == null) {
            return null
        }
        return {}
    }, [targetKey]); // don't depend on anything else, the target key has all checks, and we don't want to trigger on anything

    // works because useMemo are synced in render cycle and can be immediately accessed
    const currStatus = testObject === null ? DataStatus.pending : DataStatus.ready

    const value = useMemo(() => ({
        testObject: testObject ?? EMPTY_TEMPLATE_PAYLOAD,
        contextTemplateStatus: currStatus,
    }), [testObject, currStatus]);


    return (
        <ContextTemplateContext.Provider value={value}>
            {children}
        </ContextTemplateContext.Provider>
    );
};
