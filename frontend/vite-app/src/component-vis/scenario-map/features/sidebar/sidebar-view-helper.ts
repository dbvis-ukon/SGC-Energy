import {ScenarioOption, ScenarioStatus} from "../../contexts/data/scenario-context/scenario-types.ts";
import {useScenarioState} from "../../contexts/data/scenario-context/ScenarioContextManager.tsx";
import {useScenarioSelectorUpdater} from "./scenario-selector/use-scenario-selector.ts";
import {useScopeState} from "../../../../global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {buildingIdOf, clusterIdOf} from "../../../../global-data-handler/semantic-scope/scope-levels.ts";

/** Explicit sidebar view type combining ScenarioStatus and Edit mode*/
export const SidebarView = {
    editing: 'editing',
    error: 'error',
    loading: 'loading',
    noData: 'noData',
    baseResult: 'baseResult',
    result: 'result',
} as const;
export type SidebarView = (typeof SidebarView)[keyof typeof SidebarView];

function resolveSidebarView(
    status: ScenarioStatus,
    isEditing: boolean,
    isBaseState: boolean,
): SidebarView {
    // editing wins over everything: the editor is what the user is interacting with,
    // and a pending custom solve shouldn't replace it (when calculate is hit we leave edit mode to show loading!)
    if (isEditing) return SidebarView.editing;
    if (status === ScenarioStatus.pending) return SidebarView.loading;
    if (status === ScenarioStatus.error) return SidebarView.error;
    if (status === ScenarioStatus.absent) return SidebarView.noData;
    return isBaseState ? SidebarView.baseResult : SidebarView.result;
}

export const SidebarResultScope = {
    overview: 'overview',
    cluster: 'cluster',
    building: 'building'
}

export type SidebarResultScope = (typeof SidebarResultScope)[keyof typeof SidebarResultScope];


export function useSidebarView() {
    const {scope} = useScopeState()
    const {
        scenarioStatus, selectedScenarioOption, solverErrorMessage,
        inputScenario, selectedOutput, isSolving
    } = useScenarioState();
    const {isEditing} = useScenarioSelectorUpdater();

    // that we are in at least the clusterOverview ScopeLevel should be clear but for later maybe we need to add that
    const status: ScenarioStatus = scenarioStatus[selectedScenarioOption];
    const isBaseState: boolean = selectedScenarioOption === ScenarioOption.input;

    return {
        view: resolveSidebarView(status, isEditing, isBaseState),
        selectedScenarioOption,
        solverErrorMessage,
        inputScenario,
        selectedOutput,
        isSolving,
        isBaseState,
        selectedClusterId: clusterIdOf(scope),      // string | null
        selectedBuildingId: buildingIdOf(scope),    // string | null
    };
}