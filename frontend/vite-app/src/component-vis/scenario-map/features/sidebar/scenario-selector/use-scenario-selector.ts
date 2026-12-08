// use-custom-scenario.ts
import {useScenarioActions, useScenarioState} from "../../../contexts/data/scenario-context/ScenarioContextManager.tsx";
import {
    useScenarioParameterActions,
    useScenarioParameterState
} from "../../../contexts/data/parameter-context/ScenarioParameterContext.tsx";
import {ScenarioOption, ScenarioStatus} from "../../../contexts/data/scenario-context/scenario-types.ts";
import {
    useScopeActions,
    useScopeState
} from "../../../../../global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {ScopeLevel} from "../../../../../global-data-handler/semantic-scope/scope-levels.ts";

/** Helper function for UI Components changing the selected scenario, adding for example edit mode logic into it*/
export function useScenarioSelectorUpdater() {
    const {scope} = useScopeState()
    const {drillTo} = useScopeActions()
    const {scenarioStatus, selectedScenarioOption, prevScenarioOption} = useScenarioState()
    const {calculateCustomScenario, updateSelectedScenarioOption} = useScenarioActions();
    const {customEditing} = useScenarioParameterState();
    const {enterCustomEditing, cancelCustomEditing} = useScenarioParameterActions();

    const customStatus = scenarioStatus[ScenarioOption.custom];
    const customHasResult = customStatus === ScenarioStatus.ready;

    const updateSelectedScenario = (newOption: ScenarioOption) => {
        if (!newOption) return;

        // the base state switch toggles: turning it off returns to the previous option, which has to go through the
        // same handling as picking it directly (custom without a result opens the editor instead of waiting for one)
        const target = newOption === ScenarioOption.input && selectedScenarioOption === ScenarioOption.input
            ? prevScenarioOption
            : newOption;

        if (target === ScenarioOption.custom) {

            if (scope.level === ScopeLevel.SingleBuilding) {
                drillTo(ScopeLevel.SingleCluster, scope.clusterId);
            }

            // nothing solved for the current parameters — open the editor straight away
            if (!customHasResult) enterCustomEditing();

            updateSelectedScenarioOption(ScenarioOption.custom);
            return;
        }

        // leaving custom mid-edit discards the editing session
        if (customEditing.active) cancelCustomEditing();
        updateSelectedScenarioOption(newOption);
    };

    const calculateCustom = () => {
        calculateCustomScenario();
        cancelCustomEditing();
    }

    return {
        isEditing: customEditing.active,
        customHasResult,
        customStatus,
        updateSelectedScenario,
        enterCustomEditing,
        cancelEditing: cancelCustomEditing,
        calculateCustom,
    };
}