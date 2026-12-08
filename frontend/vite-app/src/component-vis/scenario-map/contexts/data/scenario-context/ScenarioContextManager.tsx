import React, {useCallback, useContext, useEffect, useMemo, useRef, useState} from "react";
import {ScenarioNetworkInput, ScenarioNetworkOutput} from "../../../../../api-handler/optimization-data-types.ts";
import {
    CLUSTER_SOURCE_OPTION,
    DEFAULT_SCENARIO_OPTION,
    OUTPUT_OPTIONS,
    outputKeyFor,
    ScenarioOption,
    ScenarioStatus,
    ScenarioStore,
    UnifiedScenarioNetworkType
} from "./scenario-types.ts";

import {getInputScenario, getScenarioSolution} from "../../../../../api-handler/optimization-data-requests.ts";
import {createInitialScenarioStatus, emptyStore} from "./scenario-helper.ts";
import {useScenarioParameterState} from "../parameter-context/ScenarioParameterContext.tsx";
import {isScopeAtLeast, ScopeLevel} from "../../../../../global-data-handler/semantic-scope/scope-levels.ts";
import {useScopeState} from "../../../../../global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {useFeatureFlags} from "../../../../../global-data-handler/FeatureFlagContext.tsx";


export interface ScenarioState {
    scenarioStatus: Record<ScenarioOption, ScenarioStatus>;
    solverErrorMessage: string;
    selectedScenarioOption: ScenarioOption;
    prevScenarioOption: ScenarioOption;              // where the base state toggle returns to
    unifiedScenario: UnifiedScenarioNetworkType | null;
    selectedOutput: ScenarioNetworkOutput | null;   // null when input is selected
    inputScenario: ScenarioNetworkInput | null;
    baseClusterScenario: ScenarioNetworkOutput | null; // used for cluster mapping in rendering and edit mode
    isSolving: boolean;
}

export interface ScenarioActions {
    updateSelectedScenarioOption: (option: ScenarioOption) => void;
    calculateCustomScenario: () => void;
}


const ScenarioStateContext = React.createContext<ScenarioState | undefined>(undefined);
const ScenarioActionsContext = React.createContext<ScenarioActions | undefined>(undefined);

export const useScenarioState = () => {
    const context = useContext(ScenarioStateContext);
    if (!context) {
        throw new Error('useScenarioState must be used within a ScenarioStateContextProvider');
    }
    return context;
};

export const useScenarioActions = () => {
    const context = useContext(ScenarioActionsContext);
    if (!context) {
        throw new Error('useScenarioActions must be used within a ScenarioActionsContextProvider');
    }
    return context;
};


export const ScenarioProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {
    const {scope} = useScopeState();
    const currQuarterId = isScopeAtLeast(scope, ScopeLevel.ClusterOverview) ? scope.quarterId : null;

    const {getScenarioRequestParameters, paramsVersion, customEditing} = useScenarioParameterState();
    const {scenarioLocked} = useFeatureFlags();

    const [store, setStore] = useState<ScenarioStore | null>(null);
    const [solverErrorMessage, setSolverErrorMessage] = useState('');
    const [selectedScenarioOption, setSelectedScenarioOption] =
        useState<ScenarioOption>(DEFAULT_SCENARIO_OPTION);
    const [prevScenarioOption, setPrevScenarioOption] =
        useState<ScenarioOption>(DEFAULT_SCENARIO_OPTION);

    // a store belonging to another quarter is simply not visible
    const live = store && store.key === currQuarterId ? store : null;


    // ---- input fetching ------------------------------------------------

    const requestInput = useCallback(async (quarterId: string) => {
        setStore(prev => prev?.key !== quarterId ? prev
            : {...prev, inputStatus: ScenarioStatus.pending});

        try {
            const result = await getInputScenario(quarterId);
            setStore(prev => prev?.key !== quarterId ? prev
                : {...prev, input: result, inputStatus: ScenarioStatus.ready});
            console.log('[ScenarioProvider] input scenario fetched');
        } catch (error) {
            setStore(prev => prev?.key !== quarterId ? prev
                : {...prev, inputStatus: ScenarioStatus.error});
            setSolverErrorMessage(error instanceof Error ? error.message : '?');
            console.error('[ScenarioProvider] input scenario failed:', error);
        }
    }, []);

    // ---- output solving ------------------------------------------------
    const paramsRef = useRef(getScenarioRequestParameters);
    useEffect(() => {
        paramsRef.current = getScenarioRequestParameters;
    });

    // tracks requests that have been started but not yet resolved. Writes are visible synchronously, so a second call
    // in the same tick sees the entry
    const inFlight = useRef(new Set<string>());

    const requestOutput = useCallback(async (
        option: ScenarioOption, quarterId: string, version: number,
    ) => {
        const key = outputKeyFor(option, version);
        const flightKey = `${quarterId}:${key}`;

        if (inFlight.current.has(flightKey)) return;
        inFlight.current.add(flightKey);

        // mark pending; the updater may see a store that isn't committed yet, so it
        // must tolerate prev being null or stale — the post-await writes do the real work
        setStore(prev => {
            if (prev?.key !== quarterId) return prev;
            const outputs = new Map(prev.outputs);
            outputs.delete(key);
            return {
                ...prev,
                outputs,
                outputStatus: new Map(prev.outputStatus).set(key, ScenarioStatus.pending),
            };
        });

        try {
            const response = await getScenarioSolution(quarterId, paramsRef.current(option));
            setStore(prev => prev?.key !== quarterId ? prev : {
                ...prev,
                outputs: new Map(prev.outputs).set(key, response.result),
                outputStatus: new Map(prev.outputStatus).set(key, ScenarioStatus.ready),
            });
            console.log('[ScenarioProvider] output scenario fetched');
        } catch (error) {
            setStore(prev => prev?.key !== quarterId ? prev : {
                ...prev,
                outputStatus: new Map(prev.outputStatus).set(key, ScenarioStatus.error),
            });
            setSolverErrorMessage(error instanceof Error ? error.message : '?');
            console.error('[ScenarioProvider] solve failed:', error);
        } finally {
            inFlight.current.delete(flightKey);
        }
    }, []);


    // ---- quarter change: reset store + selection, fetch input ----------
    useEffect(() => {
        if (!currQuarterId) return;

        setStore(emptyStore(currQuarterId));
        setSelectedScenarioOption(DEFAULT_SCENARIO_OPTION);
        setPrevScenarioOption(DEFAULT_SCENARIO_OPTION);
        setSolverErrorMessage('');

        // input and the first optimal solve are independent — run both, don't chain
        void requestInput(currQuarterId);
        void requestOutput(ScenarioOption.optimal, currQuarterId, paramsVersion);
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [currQuarterId, requestInput, requestOutput]);   // paramsVersion omitted, otherwise cache deleted every param change


    // ---- scenario lock: custom and the base state aren't offered, so leave them (custom also as the "previous"
    // option of the base state toggle)
    useEffect(() => {
        if (!scenarioLocked) return;
        setSelectedScenarioOption(prev =>
            prev === ScenarioOption.custom || prev === ScenarioOption.input ? DEFAULT_SCENARIO_OPTION : prev);
        setPrevScenarioOption(prev => prev === ScenarioOption.custom ? DEFAULT_SCENARIO_OPTION : prev);
    }, [scenarioLocked]);


    // ---- auto-solve the non-custom options on selection or params change, custom is handled via action
    const outputStatusMap = live?.outputStatus;
    useEffect(() => {
        if (!currQuarterId || !OUTPUT_OPTIONS.has(selectedScenarioOption)) return;
        // custom is being edited — don't solve until the user applies
        if (selectedScenarioOption == ScenarioOption.custom || customEditing.active) return;
        const key = outputKeyFor(selectedScenarioOption, paramsVersion);
        if (outputStatusMap?.get(key) !== undefined) return;

        void requestOutput(selectedScenarioOption, currQuarterId, paramsVersion);
    }, [currQuarterId, selectedScenarioOption, paramsVersion, customEditing,
        outputStatusMap, requestOutput]);


    // ---- derived views -------------------------------------------------
    const isSolving = useMemo(
        () => !!live && [...live.outputStatus.values()].some(s => s === ScenarioStatus.pending),
        [live],
    );

    const scenarioStatus: Record<ScenarioOption, ScenarioStatus> = useMemo(() => {
        const base = createInitialScenarioStatus();
        if (!live) return base;
        base[ScenarioOption.input] = live.inputStatus;
        for (const outputOption of OUTPUT_OPTIONS) {
            base[outputOption] = live.outputStatus.get(outputKeyFor(outputOption, paramsVersion))
                ?? ScenarioStatus.absent;
        }
        return base;
    }, [live, paramsVersion]);

    const inputScenario: ScenarioNetworkInput | null = useMemo(
        () => (live?.inputStatus === ScenarioStatus.ready ? live.input : null),
        [live],
    );

    const selectedOutput: ScenarioNetworkOutput | null = useMemo(() => {
        if (!live || selectedScenarioOption === ScenarioOption.input) return null;
        const key = outputKeyFor(selectedScenarioOption, paramsVersion);
        return live.outputStatus.get(key) === ScenarioStatus.ready
            ? live.outputs.get(key) ?? null : null;
    }, [live, selectedScenarioOption, paramsVersion]);

    const unifiedScenario: UnifiedScenarioNetworkType | null = useMemo(
        () => (selectedScenarioOption === ScenarioOption.input ? inputScenario : selectedOutput),
        [selectedScenarioOption, inputScenario, selectedOutput],
    );

    const baseClusterScenario = useMemo((): ScenarioNetworkOutput | null => {
        if (!live) return null;
        const key = outputKeyFor(CLUSTER_SOURCE_OPTION, paramsVersion);
        return live.outputStatus.get(key) === ScenarioStatus.ready ? live.outputs.get(key) ?? null : null;
    }, [live, paramsVersion]);


    // ---- actions --------------------------------------------------------
    const selectedRef = useRef(selectedScenarioOption);
    const prevRef = useRef(prevScenarioOption);
    useEffect(() => {
        selectedRef.current = selectedScenarioOption;
        prevRef.current = prevScenarioOption;
    });

    const actions = useMemo((): ScenarioActions => ({
        updateSelectedScenarioOption: (newOption) => {
            // input acts as a toggle back to the previous output view
            if (newOption === ScenarioOption.input) {
                const current = selectedRef.current;
                if (current === ScenarioOption.input) {
                    setSelectedScenarioOption(prevRef.current);
                    return;
                }
                setPrevScenarioOption(current);
            }
            setSelectedScenarioOption(newOption);
        },
        calculateCustomScenario: () => {
            if (!currQuarterId || scenarioLocked) return;
            // explicit run: always re-solve, even if a result exists for this version
            void requestOutput(ScenarioOption.custom, currQuarterId, paramsVersion);
        },
    }), [currQuarterId, paramsVersion, requestOutput, scenarioLocked]);


    const state = useMemo((): ScenarioState => ({
        scenarioStatus, solverErrorMessage, selectedScenarioOption, prevScenarioOption, unifiedScenario, selectedOutput,
        inputScenario, baseClusterScenario, isSolving,
    }), [scenarioStatus, solverErrorMessage, selectedScenarioOption, prevScenarioOption, unifiedScenario,
        selectedOutput, inputScenario, baseClusterScenario, isSolving]);

    return (
        <ScenarioActionsContext.Provider value={actions}>
            <ScenarioStateContext.Provider value={state}>
                {children}
            </ScenarioStateContext.Provider>
        </ScenarioActionsContext.Provider>
    );
};

