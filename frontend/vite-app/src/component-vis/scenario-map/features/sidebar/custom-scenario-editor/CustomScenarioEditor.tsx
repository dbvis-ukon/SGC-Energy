import {useState} from 'react';
import {Button, Divider, Switch, Typography} from 'antd';
import {CloseOutlined} from "@ant-design/icons";
import TechMixSlider from "../slider-components/TechMixSlider.tsx";
import RetrofitProgressSlider from "../slider-components/RetrofitProgressSlider.tsx";
import {useTranslationContext} from "../../../../../translation-handler/translation-context.tsx";
import {useScenarioParameterContext} from "../../../contexts/data/parameter-context/ScenarioParameterContext.tsx";
import {useScenarioState} from "../../../contexts/data/scenario-context/ScenarioContextManager.tsx";
import {ExplainerTerm} from "../../../../../component-ui/ui-helper/info-icon/ExplainerTerm.tsx";


interface CustomScenarioEditorProps {
    onCancel: () => void;
}

// "Individuell" scenario editor: global tech-mix + retrofit-progress overrides plus the
// "Berechnen" trigger. Only rendered while selectedFixTec === 'custom' (see ScenarioMapSidebar.tsx).
const CustomScenarioEditor = ({onCancel}: CustomScenarioEditorProps) => {

    const {t, tl} = useTranslationContext();
    const {
        userInput,
        setTechMixHpShare,
        setRetrofitBounds,
        setProviderInjectionDh,
        resetAllProviderOverrides
    } = useScenarioParameterContext()
    const {inputScenario} = useScenarioState()

    const isOptimalTechMix = userInput.t === undefined;
    // remembers the last fixed slider position so switching "Optimal" off restores it instead of
    // resetting to 50% — userInput.t itself is undefined while "Optimal" is on, so it can't hold this
    const [lastHpShare, setLastHpShare] = useState(userInput.t?.hp ?? 0.5);
    const handleTechMixChange = (hpShare: number) => {
        setLastHpShare(hpShare);
        setTechMixHpShare(hpShare);
    };

    const hpSharePercent = Math.round((userInput.t?.hp ?? lastHpShare) * 100);
    const retroLbPercent = Math.round((userInput.x_retro_lb) * 100);
    const retroUbPercent = Math.round((userInput.x_retro_ub) * 100);

    // all street-network injection points that could even inject district heating in the first
    // place — comes from baseState (static topology), independent of which scenario is loaded
    const dhInjectionProviderIds = (inputScenario?.providers ?? [])
        .filter(p => p.injection_dh)
        .map(p => p.id);
    // positively framed ("enable everywhere") so it defaults to on — nothing is rejected until
    // the user (or this toggle) explicitly rejects one, so "on" is the natural starting state
    const anyDhRejected = dhInjectionProviderIds.some(id => userInput.provider.find(p => p.id === id)?.injection_dh === false);
    const hasAnyProviderOverride = userInput.provider.length > 0;


    return (
        <div className="mt-5">
            <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8}}>
                <Typography.Title level={5} style={{color: 'white', margin: 0}}>
                    {t(tl.scenario.custom_editor_heading)}
                </Typography.Title>
                {/* closes without recalculating — just hides the editor again, same as it would
                    collapse to on its own once a result comes in */}
                <Button
                    type="text"
                    size="small"
                    icon={<CloseOutlined/>}
                    onClick={onCancel}
                    style={{color: '#ccc'}}
                />
            </div>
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
                        onChange={(checked) => setTechMixHpShare(checked ? undefined : lastHpShare)}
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
                onChange={setRetrofitBounds}
            />

            <Divider className="sidebar-divider"/>

            <div className="mt-4" style={{display: "flex", justifyContent: "space-between", alignItems: "center"}}>
                <Typography.Title level={5} style={{color: 'white', margin: 0}}>
                    <ExplainerTerm term={tl.scenario.custom_injection} display="icon"/>
                </Typography.Title>
                <div style={{display: 'flex', alignItems: 'center', gap: 6}}>
                <span style={{fontSize: 13, color: "#ccc"}}>
                    {t(tl.scenario.custom_injection_enabled_all_label)}
                </span>
                    <Switch
                        size="small"
                        checked={!anyDhRejected}
                        onChange={(checked) => setProviderInjectionDh(dhInjectionProviderIds, !checked)}
                    />
                </div>
            </div>

            <div style={{display: 'flex', justifyContent: 'space-between'}} className="mt-4">
                <Button
                    className="sidebar-full-btn custom-edit-button"
                    type="primary"
                    size="small"
                    disabled={!hasAnyProviderOverride}
                    onClick={resetAllProviderOverrides}
                    style={{padding: 0, height: 'auto', marginTop: 4}}
                >
                    {t(tl.scenario.custom_injection_reset_all_label)}
                </Button>
            </div>
        </div>
    );
};
export default CustomScenarioEditor;
