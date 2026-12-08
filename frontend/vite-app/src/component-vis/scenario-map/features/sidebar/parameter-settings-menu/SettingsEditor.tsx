import React from "react";
import {Button, Divider, Switch} from 'antd';
import NetworkParamsEditor from "./NetworkParamsEditor.tsx";
import "./settings-editor.css";
import {
    useScenarioParameterActions,
    useScenarioParameterState
} from "../../../contexts/data/parameter-context/ScenarioParameterContext.tsx";
import {useTranslationContext} from "../../../../../translation-handler/translation-context.tsx";
import {ToggleType} from "../../../contexts/data/parameter-context/scenario-parameter-helper.ts";
import {useFeatureFlags} from "../../../../../global-data-handler/FeatureFlagContext.tsx";


export interface SettingsEditorProps {
    showInputScenario: boolean;
    isSolving: boolean;
    onClose: () => void
}

const SettingsEditor: React.FC<SettingsEditorProps> = (
    {
        showInputScenario,
        isSolving,
        onClose
    }
) => {
    const {
        useNonLinearModel, saveSolution, hasUnappliedChanges, isModified,
    } = useScenarioParameterState();
    const {updateToggles, resetNetworkParams, applyParameters} = useScenarioParameterActions();

    const {t, tl} = useTranslationContext();
    // locked: show the values the precomputed scenarios use, but nothing can be changed or recalculated
    const {scenarioLocked} = useFeatureFlags();


    const applyAndClose = () => {
        applyParameters();   // new version → cached solves invalidated → auto-solve refires
        onClose();
    };

    const paramsSection = (
        <>
            <div style={{fontSize: 13, fontWeight: 600, color: '#000', marginBottom: 8}}>
                {t(tl.scenario.network_params_editor_heading)}
            </div>
            <NetworkParamsEditor readOnly={scenarioLocked}/>
        </>
    );

    // locked: only show the values the precomputed scenarios use, without any controls that would recalculate
    if (scenarioLocked) {
        return (
            <div>
                <div className="settings-locked-notice">
                    {t(tl.scenario.settings_locked_hint)}
                </div>
                {paramsSection}
            </div>
        );
    }

    return (
        <div>
            {/* two-phase nonlinear solve (`ifs` in solve_and_clean_network) instead of the default linearized model */}
            <div style={{
                display: "flex", justifyContent: "space-between", alignItems: "center",
                ...(showInputScenario ? {opacity: 0.5} : {}),
            }}>
                <span style={{fontSize: 13, color: "#333"}}>
                    {t(tl.scenario.nonlinear_toggle_label)}
                </span>
                <Switch
                    checked={useNonLinearModel}
                    onChange={(checked) => updateToggles(checked, ToggleType.useNonLinearModel)}
                    disabled={showInputScenario || isSolving}
                    size="small"
                />
            </div>

            {/* debug flag: writes the raw solution to debug/simple or debug/ifs as a txt file,
                doesn't affect the returned result */}
            <div style={{
                display: "flex", justifyContent: "space-between", alignItems: "center",
                marginTop: 8, ...(showInputScenario ? {opacity: 0.5} : {}),
            }}>
                <span style={{fontSize: 13, color: "#333"}}>
                    {t(tl.scenario.save_solution_toggle_label)}
                </span>
                <Switch
                    checked={saveSolution}
                    onChange={(checked) => updateToggles(checked, ToggleType.saveSolution)}
                    disabled={showInputScenario || isSolving}
                    size="small"
                />
            </div>

            <Divider style={{margin: '16px 0'}}/>

            {paramsSection}

            <div className="mt-4" style={{display: 'flex', justifyContent: 'flex-end', gap: 8}}>
                <Button
                    size="small"
                    disabled={!isModified || isSolving}
                    onClick={resetNetworkParams}
                >
                    {t(tl.retroFitSelector.reset_costs)}
                </Button>
                <Button
                    size="small"
                    type="primary"
                    disabled={!hasUnappliedChanges || isSolving}
                    onClick={applyAndClose}
                >
                    {t(tl.scenario.settings_save_and_calculate)}
                </Button>
            </div>
        </div>
    );
};
export default SettingsEditor;
