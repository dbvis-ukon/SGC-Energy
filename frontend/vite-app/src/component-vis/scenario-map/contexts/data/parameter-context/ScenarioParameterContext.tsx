import React, {useCallback, useContext, useEffect, useMemo, useRef, useState} from "react";

import {
    ClusterUserInput,
    DNCatalog,
    DNEdgeRole,
    DNReference,
    InputUserNetwork,
    NetworkParams,
    ScenarioSolveRequest
} from "../../../../../api-handler/optimization-data-types.ts";
import {isPrecomputedOption, ScenarioOption} from "../scenario-context/scenario-types.ts";
import {useFeatureFlags} from "../../../../../global-data-handler/FeatureFlagContext.tsx";
import {
    CustomEditing,
    DEFAULT_USER_INPUT,
    NetworkBaseKey,
    NetworkSectionKey,
    NOT_EDITING,
    ToggleType
} from "./scenario-parameter-helper.ts";
import {useScopeState} from "../../../../../global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {isScopeAtLeast, ScopeLevel} from "../../../../../global-data-handler/semantic-scope/scope-levels.ts";
import {useStaticDataContext} from "../../../../../global-data-handler/StaticDataContextManager.tsx";
import {DataStatus} from "../../../../../global-data-handler/data-helper.ts";


export interface ScenarioParameterState {
    userInput: InputUserNetwork;
    networkParams: NetworkParams;
    defaultNetworkParams: NetworkParams;
    dnCatalog: DNCatalog;
    useNonLinearModel: boolean;
    saveSolution: boolean;
    isModified: boolean;                 // differs from defaults
    hasUnappliedChanges: boolean;        // differs from last applied
    paramsVersion: number;               // identifies the applied parameter set
    customEditing: CustomEditing;
    getScenarioRequestParameters: (option: ScenarioOption) => ScenarioSolveRequest; // callback for scenario editor
}

export interface ScenarioParameterActions {
    setTechMixHpShare: (newHpShare?: number, clusterId?: number) => void;
    setRetrofitBounds: (lb: number, ub: number, clusterId?: number) => void;
    setProviderInjectionDh: (providerIds: number[], rejectDh: boolean) => void;
    resetAllProviderOverrides: () => void;
    resetClusterOverrides: (clusterId?: number) => void;
    resetUserInput: () => void;
    updateBaseNetworkParam: <K extends NetworkBaseKey>(key: K, value: NetworkParams[K]) => void;
    updateNetworkSectionParam: <S extends NetworkSectionKey, K extends keyof NetworkParams[S]>(
        section: S, key: K, value: NetworkParams[S][K]) => void;
    updateNetworkDnReference: <F extends keyof DNReference>(
        role: DNEdgeRole, field: F, value: DNReference[F]) => void;
    resetNetworkParams: () => void;
    updateToggles: (newToggleState: boolean, toggleType: ToggleType) => void;
    enterCustomEditing: () => void;
    cancelCustomEditing: () => void;
    /** commit the current parameters: bumps the version, invalidating cached solves */
    applyParameters: () => void;
}

const ScenarioParameterStateContext = React.createContext<ScenarioParameterState | undefined>(undefined);
const ScenarioParameterActionsContext = React.createContext<ScenarioParameterActions | undefined>(undefined);


export const useScenarioParameterState = () => {
    const context = useContext(ScenarioParameterStateContext);
    if (!context) {
        throw new Error('useScenarioParameterState must be used within a ScenarioParameterStateProvider');
    }
    return context;
};

export const useScenarioParameterActions = () => {
    const context = useContext(ScenarioParameterActionsContext);
    if (!context) {
        throw new Error('useScenarioParameterActions must be used within a ScenarioParameterActionProvider');
    }
    return context;
};

/** convenience for UI that needs both; prefer the narrow hooks in hot paths */
export const useScenarioParameterContext = () => ({...useScenarioParameterState(), ...useScenarioParameterActions()})


export const ParameterSelectorProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {
    const {scope} = useScopeState()
    const currQuarterId = isScopeAtLeast(scope, ScopeLevel.ClusterOverview) ? scope.quarterId : null;

    const {initialNetworkParams, dnCatalog, staticDataStatus} = useStaticDataContext();
    const staticKey = staticDataStatus === DataStatus.ready ? 'static' : null;
    const {scenarioLocked} = useFeatureFlags();

    // ---- keyed stores --------------------------------------------------
    // user input holds cluster ids, so it is only valid for the quarter it was built in
    const [userInputStore, setUserInputStore] =
        useState<{ key: string; value: InputUserNetwork } | null>(null);
    // network params are static-data-scoped; absent store means "untouched defaults"
    const [netStore, setNetStore] =
        useState<{ key: string; value: NetworkParams } | null>(null);

    const userInput: InputUserNetwork = userInputStore?.key === currQuarterId
        ? userInputStore.value : DEFAULT_USER_INPUT;
    const networkParams: NetworkParams = netStore?.key === staticKey
        ? netStore.value : initialNetworkParams;


    // ---- writers that can't target the wrong key -----------------------
    const editUserInput = useCallback((fn: (prev: InputUserNetwork) => InputUserNetwork) => {
        if (!currQuarterId) return;
        setUserInputStore(prev => ({
            key: currQuarterId,
            value: fn(prev?.key === currQuarterId ? prev.value : DEFAULT_USER_INPUT),
        }));
    }, [currQuarterId]);

    const editNetworkParams = useCallback((fn: (prev: NetworkParams) => NetworkParams) => {
        if (!staticKey) return;
        setNetStore(prev => ({
            key: staticKey,
            value: fn(prev?.key === staticKey ? prev.value : structuredClone(initialNetworkParams)),
        }));
    }, [staticKey, initialNetworkParams]);


    // ---- version + editing ---------------------------------------------
    const [paramsVersion, setParamsVersion] = useState(0);
    const [customEditing, setCustomEditing] = useState<CustomEditing>(NOT_EDITING);

    const [useNonLinearModel, setUseNonLinearModel] = useState(false);
    const [saveSolution, setSaveSolution] = useState(false);
    const [appliedToggles, setAppliedToggles] = useState<[boolean, boolean]>([false, false]);

    const [dirtyFromDefault, setDirtyFromDefault] = useState<Set<string>>(() => new Set());
    const [dirtyFromApplied, setDirtyFromApplied] = useState<Set<string>>(() => new Set());
    const [userInputDirty, setUserInputDirty] = useState(false);

    // a quarter change invalidates the whole editing session
    useEffect(() => {
        setParamsVersion(v => v + 1);
        setCustomEditing(NOT_EDITING);
        setDirtyFromApplied(new Set());
        setUserInputDirty(false);
    }, [currQuarterId]);
    // isn't strictly needed or timing sensitive, so we can use an effect for this

    const markDirty = useCallback((
        ident: string,
        newValue: string | number | boolean,
        defaultValue: string | number | boolean,
    ) => {
        const toggle = (s: Set<string>) => {
            const copy = new Set(s);
            if (newValue === defaultValue) copy.delete(ident); else copy.add(ident);
            return copy;
        };
        setDirtyFromDefault(toggle);
        setDirtyFromApplied(prev => new Set(prev).add(ident));  // always dirty vs. applied
    }, []);


    // ---- user input accessors ------------------------
    const setTechMixHpShare = useCallback((newHpShare?: number, clusterId?: number) => {
        setUserInputDirty(true);
        editUserInput(prev => {
            if (clusterId === undefined) {
                return {...prev, t: newHpShare !== undefined ? {hp: newHpShare, dh: 1 - newHpShare} : undefined};
            }
            const existing = prev.cluster.find(c => c.id === clusterId);
            const updated: ClusterUserInput = {
                ...existing, id: clusterId,
                t: newHpShare !== undefined ? {hp: newHpShare, dh: 1 - newHpShare} : undefined,
            };
            const rest = prev.cluster.filter(c => c.id !== clusterId);
            const hasOverride = updated.t !== undefined || updated.x_retro_fix !== undefined
                || updated.x_retro_lb !== undefined || updated.x_retro_ub !== undefined;
            return {...prev, cluster: hasOverride ? [...rest, updated] : rest};
        });
    }, [editUserInput]);

    const setRetrofitBounds = useCallback((lb: number, ub: number, clusterId?: number) => {
        setUserInputDirty(true);
        editUserInput(prev => {
            if (clusterId === undefined) return {...prev, x_retro_lb: lb, x_retro_ub: ub};
            const existing = prev.cluster.find(c => c.id === clusterId);
            const updated: ClusterUserInput = {...existing, id: clusterId, x_retro_lb: lb, x_retro_ub: ub};
            return {...prev, cluster: [...prev.cluster.filter(c => c.id !== clusterId), updated]};
        });
    }, [editUserInput]);

    const resetClusterOverrides = useCallback((clusterId?: number) => {
        setUserInputDirty(true);
        editUserInput(prev => ({
            ...prev,
            // undefined = clear all; a specific id = drop just that one
            cluster: clusterId === undefined ? [] : prev.cluster.filter(c => c.id !== clusterId),
        }));
    }, [editUserInput]);

    const setProviderInjectionDh = useCallback((providerIds: number[], rejectDh: boolean) => {
        setUserInputDirty(true);
        editUserInput(prev => {
            if (rejectDh) {
                const existing = new Set(prev.provider.map(p => p.id));
                const additions = providerIds.filter(id => !existing.has(id))
                    .map(id => ({id, injection_elec: true, injection_dh: false}));
                return {...prev, provider: [...prev.provider, ...additions]};
            }
            const remove = new Set(providerIds);
            return {...prev, provider: prev.provider.filter(p => !remove.has(p.id))};
        });
    }, [editUserInput]);

    const resetAllProviderOverrides = useCallback(() => {
        setUserInputDirty(true);
        editUserInput(prev => ({...prev, provider: []}));
    }, [editUserInput]);

    const resetUserInput = useCallback(() => {
        setUserInputDirty(false);
        editUserInput(() => DEFAULT_USER_INPUT);
    }, [editUserInput]);


    // ---- network params ------------------------

    const updateBaseNetworkParam = useCallback(<K extends NetworkBaseKey>(key: K, value: NetworkParams[K]) => {
        editNetworkParams(prev => ({...prev, [key]: value}));
        markDirty(key, value as never, initialNetworkParams[key] as never);
    }, [editNetworkParams, markDirty, initialNetworkParams]);

    const updateNetworkSectionParam = useCallback(<S extends NetworkSectionKey, K extends keyof NetworkParams[S]>(
        section: S, key: K, value: NetworkParams[S][K],
    ) => {
        editNetworkParams(prev => ({...prev, [section]: {...prev[section], [key]: value}}));
        markDirty(section + String(key), value as never, initialNetworkParams[section][key] as never);
    }, [editNetworkParams, markDirty, initialNetworkParams]);

    const updateNetworkDnReference = useCallback(<F extends keyof DNReference>(
        role: DNEdgeRole, field: F, value: DNReference[F],
    ) => {
        editNetworkParams(prev => ({
            ...prev,
            dn_reference: {...prev.dn_reference, [role]: {...prev.dn_reference[role], [field]: value}},
        }));
        markDirty(`dn_reference${String(role)}${String(field)}`, value as never,
            initialNetworkParams.dn_reference[role][field] as never);
    }, [editNetworkParams, markDirty, initialNetworkParams]);

    const resetNetworkParams = useCallback(() => {
        setNetStore(null);                 // absent store == pristine defaults
        setUseNonLinearModel(false);
        setSaveSolution(false);
        setDirtyFromDefault(new Set());
        setDirtyFromApplied(new Set());
    }, []);

    const updateToggles = useCallback((newState: boolean, toggleType: ToggleType) => {
        if (toggleType === ToggleType.useNonLinearModel) setUseNonLinearModel(newState);
        else if (toggleType === ToggleType.saveSolution) setSaveSolution(newState);
        else console.error(`Unknown toggleType provided: ${toggleType}`);
    }, []);


    // ---- derived flags --------------------------------------------------
    const isModified = useMemo(
        () => dirtyFromDefault.size > 0 || userInputDirty || useNonLinearModel || saveSolution,
        [dirtyFromDefault, userInputDirty, useNonLinearModel, saveSolution],
    );

    // only what changes the fixed scenarios: network params and solver toggles, not the custom user input
    const solverSettingsModified = useMemo(
        () => dirtyFromDefault.size > 0 || useNonLinearModel || saveSolution,
        [dirtyFromDefault, useNonLinearModel, saveSolution],
    );

    const hasUnappliedChanges = useMemo(
        () => dirtyFromApplied.size > 0
            || appliedToggles[0] !== useNonLinearModel
            || appliedToggles[1] !== saveSolution,
        [dirtyFromApplied, appliedToggles, useNonLinearModel, saveSolution],
    );

    // ---- editing + apply ------------------------------------------------
    const versionRef = useRef(paramsVersion);
    useEffect(() => {
        versionRef.current = paramsVersion;
    });

    const enterCustomEditing = useCallback(() => {
        setCustomEditing({active: true, startedFromVersion: versionRef.current});
    }, []);

    const cancelCustomEditing = useCallback(() => setCustomEditing(NOT_EDITING), []);

    const applyParameters = useCallback(() => {
        setParamsVersion(v => v + 1);
        setDirtyFromApplied(new Set());
        setAppliedToggles([useNonLinearModel, saveSolution]);
        setCustomEditing(NOT_EDITING);
    }, [useNonLinearModel, saveSolution]);

    // ---- scenario lock ----------------------------------------------------
    // Locking ends any custom editing. With modified params the lock changes what gets requested (stored vs. fresh
    // solve), so bump the version to drop the cached results; with defaults both are the same request.
    const prevLockedRef = useRef(scenarioLocked);
    useEffect(() => {
        if (prevLockedRef.current === scenarioLocked) return;
        prevLockedRef.current = scenarioLocked;
        if (scenarioLocked) setCustomEditing(NOT_EDITING);
        if (solverSettingsModified) setParamsVersion(v => v + 1);
    }, [scenarioLocked, solverSettingsModified]);

    // The fixed scenarios (optimal/hp/dh/mixed) are defined only in opt (PRECOMPUTED_SCENARIOS), we just name them.
    // Without solver setting changes opt returns the stored solution, otherwise it solves the same scenario freshly.
    // When locked only the stored solutions are requested (and the settings are read-only).
    const getScenarioRequestParameters = useCallback(
        (option: ScenarioOption): ScenarioSolveRequest => {
            if (isPrecomputedOption(option)) {
                if (scenarioLocked || !solverSettingsModified || staticKey == null) return {scenario: option};
                return {
                    scenario: option,
                    param: networkParams,
                    ifs: useNonLinearModel,
                    save_solution: saveSolution,
                };
            }

            // custom: the user's own constraints from the editor
            return {
                user_input: userInput,
                param: staticKey == null ? undefined : networkParams, // defaults not loaded yet -> opt defaults
                ifs: useNonLinearModel,
                save_solution: saveSolution,
            }
        }
        , [userInput, networkParams, useNonLinearModel, saveSolution, solverSettingsModified, staticKey, scenarioLocked]);

    const state = useMemo((): ScenarioParameterState => ({
        userInput, networkParams, defaultNetworkParams: initialNetworkParams, dnCatalog, useNonLinearModel,
        saveSolution, isModified, hasUnappliedChanges, paramsVersion, customEditing, getScenarioRequestParameters
    }), [userInput, networkParams, initialNetworkParams, dnCatalog, useNonLinearModel, saveSolution, isModified,
        hasUnappliedChanges, paramsVersion, customEditing, getScenarioRequestParameters]);

    const actions = useMemo((): ScenarioParameterActions => ({
        setTechMixHpShare, setRetrofitBounds, setProviderInjectionDh, resetAllProviderOverrides,
        resetClusterOverrides, resetUserInput, updateBaseNetworkParam, updateNetworkSectionParam,
        updateNetworkDnReference, resetNetworkParams, updateToggles,
        enterCustomEditing, cancelCustomEditing, applyParameters,
    }), [setTechMixHpShare, setRetrofitBounds, setProviderInjectionDh, resetAllProviderOverrides,
        resetClusterOverrides, resetUserInput, updateBaseNetworkParam, updateNetworkSectionParam,
        updateNetworkDnReference, resetNetworkParams, updateToggles,
        enterCustomEditing, cancelCustomEditing, applyParameters]);

    return (
        <ScenarioParameterActionsContext.Provider value={actions}>
            <ScenarioParameterStateContext.Provider value={state}>
                {children}
            </ScenarioParameterStateContext.Provider>
        </ScenarioParameterActionsContext.Provider>
    );
};

