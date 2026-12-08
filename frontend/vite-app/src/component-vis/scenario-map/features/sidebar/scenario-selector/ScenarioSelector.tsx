import React, {useMemo} from "react";
import {Radio, RadioChangeEvent, Switch, Typography} from 'antd';

import './scenario-selector.css'
import {useScenarioState} from "../../../contexts/data/scenario-context/ScenarioContextManager.tsx";
import {useTranslationContext} from "../../../../../translation-handler/translation-context.tsx";
import {SelectOption} from "../../../../../component-ui/ui-helper/types.ts";
import {ScenarioOption, ScenarioOptionsNamingMap} from "../../../contexts/data/scenario-context/scenario-types.ts";
import {useScenarioSelectorUpdater} from "./use-scenario-selector.ts";
import {useFeatureFlags} from "../../../../../global-data-handler/FeatureFlagContext.tsx";
import {ExplainerInfoText} from "../../../../../component-ui/ui-helper/info-icon/ExplainerInfo.tsx";


export interface ScenarioSelectorProps {
    showInputScenario: boolean;
}

const ScenarioSelector: React.FC<ScenarioSelectorProps> = ({showInputScenario}) => {
    const {selectedScenarioOption, isSolving} = useScenarioState();
    const {updateSelectedScenario} = useScenarioSelectorUpdater();
    const {t, tl} = useTranslationContext();

    const {scenarioLocked} = useFeatureFlags();

    // precomputed scenarios, always offered
    const fixTecOptions: SelectOption[] = useMemo(() => ([
        {label: t(ScenarioOptionsNamingMap[ScenarioOption.optimal]), value: ScenarioOption.optimal},
        {label: t(ScenarioOptionsNamingMap[ScenarioOption.hp]), value: ScenarioOption.hp},
        {label: t(ScenarioOptionsNamingMap[ScenarioOption.dh]), value: ScenarioOption.dh},
        {label: t(ScenarioOptionsNamingMap[ScenarioOption.mixed]), value: ScenarioOption.mixed},
    ]), [t]);

    const customOptions: SelectOption[] = useMemo(() => ([
        {label: t(ScenarioOptionsNamingMap[ScenarioOption.custom]), value: ScenarioOption.custom},
    ]), [t]);

    const onSelect = (e: RadioChangeEvent) => {
        const newVal: ScenarioOption = e.target.value;
        updateSelectedScenario(newVal)
    };

    return (
        <div>
            <Typography.Title level={5} style={{color: '#fff', marginBottom: 8}}>
                <ExplainerInfoText info="scenario_selection" placement="right">
                    {t(tl.scenario.scenario_select_title)}
                </ExplainerInfoText>
            </Typography.Title>
            <Radio.Group
                className="scenario-selector"
                value={selectedScenarioOption}
                onChange={onSelect}
                disabled={isSolving}
                buttonStyle="solid"
                options={fixTecOptions}
                optionType="button"
            />

            {/* custom solves run SCIP on demand and the base state is an expert view, neither is offered when the
                deployment is locked to the precomputed scenarios */}
            {!scenarioLocked && (
                <fieldset className="scenario-selector-segment">
                    <legend className="scenario-selector-segment-title">
                        {t(tl.scenario.advanced_section_title)}
                    </legend>
                    <Radio.Group
                        className="scenario-selector scenario-selector-single"
                        value={selectedScenarioOption}
                        onChange={onSelect}
                        disabled={isSolving}
                        buttonStyle="solid"
                        options={customOptions}
                        optionType="button"
                    />
                    <div style={{display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 10}}>
                        <span style={{fontSize: 13, color: "#ccc"}}>
                            {t(tl.scenario.baseline_toggle_label)}
                        </span>
                        <Switch
                            checked={showInputScenario}
                            onChange={() => {
                                // toggle logic handled inside the "useScenarioSelectorUpdater" or simply "useScenarioActions"
                                updateSelectedScenario(ScenarioOption.input)
                            }}
                            size="small"
                        />
                    </div>
                </fieldset>
            )}
        </div>
    );
};
export default ScenarioSelector;
