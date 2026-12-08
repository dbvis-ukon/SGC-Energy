import React, {useCallback, useEffect, useRef, useState} from "react";
import {Button, Divider, Modal} from 'antd';
import {MenuFoldOutlined, MenuUnfoldOutlined, SettingOutlined} from "@ant-design/icons";


import ScenarioSelector from "./scenario-selector/ScenarioSelector.tsx";
import OutputResultWrapper from "./scenario-viewer/OutputResultWrapper.tsx";
import CustomScenarioEditor from "./custom-scenario-editor/CustomScenarioEditor.tsx";
import ClusterScenarioEditor from "./custom-scenario-editor/ClusterScenarioEditor.tsx";
import SettingsEditor from "./parameter-settings-menu/SettingsEditor.tsx";
import SideBarLoadingState from "./fallback-views/SideBarLoadingState.tsx";
import SideBarErrorState from "./fallback-views/SideBarErrorState.tsx";
import InputResultWrapper from "./scenario-viewer/input/InputResultWrapper.tsx";

import "./sidebar-styles.css"
import {ScenarioOption} from "../../contexts/data/scenario-context/scenario-types.ts";
import {useScenarioSelectorUpdater} from "./scenario-selector/use-scenario-selector.ts";
import SideBarNoDataState from "./fallback-views/SideBarNoDataState.tsx";
import {useTranslationContext} from "../../../../translation-handler/translation-context.tsx";
import {SidebarResultScope, SidebarView, useSidebarView} from "./sidebar-view-helper.ts";
import {useFeatureFlags} from "../../../../global-data-handler/FeatureFlagContext.tsx";
import QuarterOverviewPanel from "./quarter-overview/QuarterOverviewPanel.tsx";
import {useScopeState} from "../../../../global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {ScopeLevel} from "../../../../global-data-handler/semantic-scope/scope-levels.ts";
import {useSidebarState} from "./SidebarStateContext.tsx";
import {useSwipeToClose} from "./use-swipe-to-close.ts";


export interface ScenarioMapSidebarProps {
    sideBarWidth: number;
    sidebarCollapsed: boolean;
    setSidebarCollapsed: (collapsed: boolean) => void;
}

const ScenarioMapSidebarWrapper: React.FC<ScenarioMapSidebarProps> = (
    {
        sideBarWidth,
        sidebarCollapsed,
        setSidebarCollapsed
    }) => {

    const {
        isEditing,
        customHasResult: canExitEditing,
        enterCustomEditing,
        cancelEditing,
        calculateCustom
    } = useScenarioSelectorUpdater()
    const {
        view,
        selectedScenarioOption,
        solverErrorMessage,
        inputScenario,
        selectedOutput,
        isSolving,
        isBaseState,
        selectedClusterId,
        selectedBuildingId,
    } = useSidebarView()
    const {t, tl} = useTranslationContext();
    const {scenarioLocked} = useFeatureFlags();
    const {scope} = useScopeState();
    const isQuarterOverview = scope.level === ScopeLevel.QuarterOverview;


    const {showDrillHint, consumeResultScroll} = useSidebarState();
    const wrapperRef = useRef<HTMLDivElement>(null);
    const closeSidebar = useCallback(() => setSidebarCollapsed(true), [setSidebarCollapsed]);
    const swipeHandlers = useSwipeToClose(wrapperRef, !sidebarCollapsed, closeSidebar);

    const [settingsOpen, setSettingsOpen] = useState(false);
    const [activeResultTab, setActiveResultTab] = useState<SidebarResultScope>(SidebarResultScope.overview);

    // jump to the cluster tab as soon as one gets selected on the map
    useEffect(() => {
        if (selectedBuildingId !== null) {
            setActiveResultTab(SidebarResultScope.building);
        } else if (selectedClusterId !== null) {
            setActiveResultTab(SidebarResultScope.cluster);
        } else {
            setActiveResultTab(SidebarResultScope.overview);
        }
    }, [selectedClusterId, selectedBuildingId]);

    // opened via the drill hint: bring the result tabs (now on the cluster/building tab) into view.
    // Results may still be loading, so retry a few frames until the tabs exist.
    useEffect(() => {
        if (sidebarCollapsed || !consumeResultScroll()) return;
        let tries = 0;
        let raf = 0;
        const tryScroll = () => {
            const tabs = wrapperRef.current?.querySelector('.result-tabs');
            if (tabs) tabs.scrollIntoView({behavior: 'smooth', block: 'start'});
            else if (tries++ < 30) raf = requestAnimationFrame(tryScroll);
        };
        raf = requestAnimationFrame(tryScroll);
        return () => cancelAnimationFrame(raf);
    }, [sidebarCollapsed, consumeResultScroll]);


    return (
        <div
            ref={wrapperRef}
            className={"scenario-map-sidebar-wrapper" + (sidebarCollapsed ? " scenario-map-sidebar-wrapper--collapsed" : "")}
            style={{
                width: sideBarWidth,
                overflowY: sidebarCollapsed ? "hidden" : "auto",
                zIndex: 3000,
                transition: "width 0.2s ease",
            }}
            // collapsed: the whole strip opens the sidebar, not just the toggle
            onClick={sidebarCollapsed ? () => setSidebarCollapsed(false) : undefined}
            {...swipeHandlers}
        >
            <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
                <span className="sidebar-toggle">
                    <Button
                        type="text"
                        icon={sidebarCollapsed ? <MenuFoldOutlined/> : <MenuUnfoldOutlined/>}
                        onClick={e => {
                            e.stopPropagation(); // the collapsed strip would open it again
                            setSidebarCollapsed(!sidebarCollapsed);
                        }}
                        style={{color: '#fff', fontSize: 20}}
                        title={showDrillHint ? t(tl.scenario.sidebar_new_results_hint) : undefined}
                    />
                </span>

                {/* when locked the settings stay visible but read-only, see SettingsEditor */}
                {!sidebarCollapsed && !isBaseState && !isQuarterOverview && (
                    <Button
                        type="text"
                        icon={<SettingOutlined/>}
                        onClick={() => setSettingsOpen(true)}
                        style={{color: '#ccc', fontSize: 20}}
                        title={t(tl.scenario.settings_modal_heading)}
                    />
                )}
            </div>

            {/* collapsed strip: say what's inside, so it doesn't look like an empty bar */}
            {sidebarCollapsed && (
                <div className="sidebar-collapsed-column">
                    {/* drilled in while collapsed: new results wait in the sidebar */}
                    {showDrillHint && <span className="sidebar-drill-hint" aria-hidden>!</span>}
                    <div className="sidebar-collapsed-label">
                        <span>
                            {t(isQuarterOverview ? tl.scenario.sidebar_collapsed_label_quarters : tl.scenario.sidebar_collapsed_label_scenarios)}
                        </span>
                    </div>
                </div>
            )}

            {/* quarter overview: no quarter entered yet, so nothing scenario related */}
            {!sidebarCollapsed && isQuarterOverview && (
                <div style={{minWidth: sideBarWidth - 34, paddingTop: 8, paddingBottom: 8}}>
                    <QuarterOverviewPanel/>
                </div>
            )}

            {!sidebarCollapsed && !isQuarterOverview && (
                <div style={{minWidth: sideBarWidth - 34, paddingTop: 8, paddingBottom: 8}}>
                    <ScenarioSelector
                        showInputScenario={view === SidebarView.baseResult}
                    />

                    {!scenarioLocked && selectedScenarioOption === ScenarioOption.custom && view !== SidebarView.loading && (
                        <>
                            <Divider className="sidebar-divider"/>
                            <div className="mt-5" style={{display: 'flex', justifyContent: 'center'}}>
                                <Button
                                    className="sidebar-full-btn custom-edit-toggle"
                                    onClick={isEditing ? cancelEditing : enterCustomEditing}
                                    disabled={isEditing && !canExitEditing}
                                >
                                    {t(isEditing
                                        ? tl.scenario.custom_editor_exit_link
                                        : tl.scenario.custom_editor_edit_link)}
                                </Button>
                            </div>
                        </>
                    )}

                    {view === SidebarView.error && (
                        <SideBarErrorState
                            option={selectedScenarioOption}
                            solverError={solverErrorMessage}
                        />
                    )}

                    {view === SidebarView.loading && (
                        <SideBarLoadingState
                            option={selectedScenarioOption}
                        />
                    )}

                    {view === SidebarView.noData && (
                        <SideBarNoDataState/>
                    )}

                    {!scenarioLocked && view === SidebarView.editing && (
                        <>
                            <CustomScenarioEditor onCancel={cancelEditing}/>

                            {/* scope manager guarantees clusterId at this depth */}
                            {selectedClusterId && (
                                <>
                                    <Divider className="sidebar-divider"/>
                                    <ClusterScenarioEditor clusterId={parseInt(selectedClusterId)}/>
                                </>
                            )}

                            <Divider className="sidebar-divider"/>
                            <div className="mt-5" style={{display: 'flex', justifyContent: 'center'}}>
                                <Button
                                    className="sidebar-full-btn custom-edit-button custom-edit-button-calc"
                                    type="primary"
                                    onClick={calculateCustom}
                                    disabled={isSolving}>
                                    {t(tl.retroFitSelector.btn_calc)}
                                </Button>
                            </div>
                        </>
                    )}

                    {view === SidebarView.baseResult && (
                        <>
                            <Divider className="sidebar-divider"/>
                            <InputResultWrapper
                                currBaseState={inputScenario!}
                                selectedClusterId={selectedClusterId}
                                selectedBuildingId={selectedBuildingId}
                                activeResultTab={activeResultTab}
                                setActiveResultTab={setActiveResultTab}
                            />
                        </>
                    )}

                    {view === SidebarView.result && (
                        <>
                            <Divider className="sidebar-divider"/>
                            <OutputResultWrapper
                                currScenario={selectedOutput!}
                                selectedClusterId={selectedClusterId}
                                selectedBuildingId={selectedBuildingId}
                                activeResultTab={activeResultTab}
                                setActiveResultTab={setActiveResultTab}
                            />
                        </>
                    )}

                    {(view === SidebarView.baseResult || view === SidebarView.result) && (
                        <div style={{fontSize: 12, color: '#aaa', marginTop: 16, textAlign: 'center'}}>
                            {t(tl.retroFitResult.prices_net_vat)}
                        </div>
                    )}
                </div>
            )}

            <Modal
                title={t(tl.scenario.settings_modal_heading)}
                open={settingsOpen}
                onCancel={() => setSettingsOpen(false)}
                footer={null}
                width={420}
                zIndex={3100} // above map popups/tooltip (MapPopup.tsx: 2500/3000)
                styles={{body: {maxHeight: 'calc(100vh - 200px)', overflowY: 'auto', paddingRight: 12}}}
            >
                <SettingsEditor
                    showInputScenario={view === SidebarView.baseResult}
                    isSolving={isSolving}
                    onClose={() => setSettingsOpen(false)}
                />
            </Modal>

        </div>
    );
};
export default ScenarioMapSidebarWrapper;
