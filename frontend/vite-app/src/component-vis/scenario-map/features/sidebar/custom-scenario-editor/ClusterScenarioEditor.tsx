import React, {useState} from 'react';
import {Button, Switch, Typography} from 'antd';

import TechMixSlider from "../slider-components/TechMixSlider.tsx";
import RetrofitProgressSlider from "../slider-components/RetrofitProgressSlider.tsx";
import {useTranslationContext} from "../../../../../translation-handler/translation-context.tsx";
import {useScenarioParameterContext} from "../../../contexts/data/parameter-context/ScenarioParameterContext.tsx";
import {ExplainerTerm} from "../../../../../component-ui/ui-helper/info-icon/ExplainerTerm.tsx";


export interface ClusterScenarioEditorProps {
    clusterId: number // require number here even though clusterIds in Scope are strings
}

// Per-cluster tech-mix + retrofit-progress override for the "Individuell" scenario
const ClusterScenarioEditor: React.FC<ClusterScenarioEditorProps> = (
    {
        clusterId
    }) => {

    const {t, tl} = useTranslationContext();
    const {userInput, setTechMixHpShare, setRetrofitBounds, resetClusterOverrides} = useScenarioParameterContext()

    const clusterOverride = userInput.cluster.find(c => c.id === clusterId);
    // "Optimal" only means anything while global is itself Optimal — an un-overridden cluster
    // under a *fixed* global value still inherits that fixed value
    const isGlobalOptimal = userInput.t === undefined;
    const isOptimalTechMix = clusterOverride?.t === undefined && isGlobalOptimal;
    const [lastHpShare, setLastHpShare] = useState(clusterOverride?.t?.hp ?? userInput.t?.hp ?? 0.5);
    const handleTechMixChange = (hpShare: number) => {
        setLastHpShare(hpShare);
        setTechMixHpShare(hpShare, clusterId);
    };

    // both fall back to the current global value whenever this cluster has no override of its own
    const hpSharePercent = Math.round((clusterOverride?.t?.hp ?? userInput.t?.hp ?? lastHpShare) * 100);
    const retroLbPercent = Math.round((clusterOverride?.x_retro_lb ?? userInput.x_retro_lb) * 100);
    const retroUbPercent = Math.round((clusterOverride?.x_retro_ub ?? userInput.x_retro_ub) * 100);

    const hasOwnOverride = clusterOverride !== undefined;
    const hasAnyOverride = userInput.cluster.length > 0;

    return (
        <div className="mt-5">
            <Typography.Title level={5} style={{color: '#fff', marginBottom: 8}}>
                {t(tl.scenario.cluster_editor_heading)} ({t(tl.scenario.cluster_info_title)} {clusterId})
            </Typography.Title>
            <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
                <span style={{fontSize: 13, color: "#ccc"}}>
                    <ExplainerTerm term={tl.scenario.custom_tech_mix_label} display="icon"/>
                </span>
                <div style={{display: 'flex', alignItems: 'center', gap: 6}}>
                    <span style={{fontSize: 12, color: "#ccc"}}>
                        {t(tl.scenario.option_optimal)}
                    </span>
                    <Switch
                        size="small"
                        checked={isOptimalTechMix}
                        disabled={!isGlobalOptimal}
                        onChange={(checked) => setTechMixHpShare(checked ? undefined : lastHpShare, clusterId)}
                    />
                </div>
            </div>
            {!isOptimalTechMix &&
                <TechMixSlider hpSharePercent={hpSharePercent} onChange={handleTechMixChange}/>}
            <span className="mt-4" style={{fontSize: 13, color: "#ccc", display: 'block'}}>
                <ExplainerTerm term={tl.scenario.custom_retrofit_label} display="icon"/>
            </span>
            <RetrofitProgressSlider
                lbPercent={retroLbPercent}
                ubPercent={retroUbPercent}
                onChange={(lb, ub) => setRetrofitBounds(lb, ub, clusterId)}
            />

            <div style={{display: 'flex', justifyContent: 'space-between'}} className="mt-4">
                <Button
                    className="sidebar-full-btn custom-edit-button"
                    type="primary"
                    size="small"
                    disabled={!hasOwnOverride}
                    onClick={() => resetClusterOverrides(clusterId)}
                    style={{padding: 0, height: 'auto'}}
                >
                    {t(tl.scenario.cluster_editor_reset_button)}
                </Button>
                <Button
                    className="sidebar-full-btn custom-edit-button"
                    type="primary"
                    size="small"
                    disabled={!hasAnyOverride}
                    onClick={() => resetClusterOverrides()}
                    style={{padding: 0, height: 'auto'}}
                >
                    {t(tl.scenario.cluster_editor_reset_all_button)}
                </Button>
            </div>
        </div>
    );
};
export default ClusterScenarioEditor;
