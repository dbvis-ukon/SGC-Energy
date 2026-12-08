import React, {useMemo} from "react";
import {ConfigProvider, Tabs} from 'antd';
import OutputQuarterView from "./OutputQuarterView.tsx";
import OutputClusterView from "./OutputClusterView.tsx";
import OutputBuildingView from "./OutputBuildingView.tsx";
import {ScenarioNetworkOutput} from "../../../../../api-handler/optimization-data-types.ts";
import {useTranslationContext} from "../../../../../translation-handler/translation-context.tsx";
import {SidebarResultScope} from "../sidebar-view-helper.ts";
import {ExplainerInfoText} from "../../../../../component-ui/ui-helper/info-icon/ExplainerInfo.tsx";
import {ExplainerTerm} from "../../../../../component-ui/ui-helper/info-icon/ExplainerTerm.tsx";


export interface ScenarioResultSectionProps {
    currScenario: ScenarioNetworkOutput,
    selectedClusterId: string | null,
    selectedBuildingId: string | null,
    activeResultTab: SidebarResultScope,
    setActiveResultTab: (newSidebarResultScope: SidebarResultScope) => void,
}

const OutputResultWrapper: React.FC<ScenarioResultSectionProps> = (
    {
        currScenario,
        selectedClusterId,
        selectedBuildingId,
        activeResultTab,
        setActiveResultTab
    }) => {

    const {t, tl, numberFormatHelper} = useTranslationContext();

    const currCluster = useMemo(() => {
        return currScenario.clusters.find(c => String(c.id) === selectedClusterId);
    }, [currScenario, selectedClusterId]);

    const currBuilding = useMemo(() => {
        return currScenario.buildings.find(c => String(c.id) === selectedBuildingId);
    }, [currScenario, selectedBuildingId]);


    return (
        <div className="mt-5">

            {/* pulled out of ScenarioViewerWrapper so it stays visible across both tabs */}
            <div style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "baseline",
                marginBottom: 16
            }}>
                    <span style={{fontSize: 15, fontWeight: 600, color: "#fff"}}>
                        <ExplainerTerm term={tl.scenario.scenario_cost_total} display="icon"/>
                    </span>
                <span style={{fontSize: 15, fontWeight: 600, color: "#fff"}}>
                        {numberFormatHelper(currScenario.costs.total, 1)} {t(tl.units.m_euro_pa)}
                    </span>
            </div>
            <ConfigProvider
                theme={{
                    components: {
                        Tabs: {
                            itemColor: 'rgba(255,255,255,0.65)',   // unselected
                            itemHoverColor: '#fff',
                            itemSelectedColor: '#fff',             // selected label
                            itemActiveColor: "#1677ff",               // while pressed
                            inkBarColor: "#1677ff",                   // the underline
                            titleFontSize: 14,
                            horizontalItemGutter: 24,
                            horizontalMargin: '0 0 12px 0',        // gap to the content below
                            colorBorderSecondary: 'rgba(255,255,255,0.15)', // hairline under the bar
                        },
                    },
                }}
            >
                <Tabs
                    className="result-tabs"
                    activeKey={activeResultTab}
                    onChange={(key: string) => setActiveResultTab(key as SidebarResultScope)}
                    items={[
                        {
                            key: SidebarResultScope.overview,
                            label: t(tl.scenario.scenario_overview_heading),
                            children: <OutputQuarterView currScenario={currScenario}/>,
                        },
                        ...(currCluster ? [{
                            key: SidebarResultScope.cluster,
                            label: (
                                <ExplainerInfoText info="building_cluster">
                                    {t(tl.scenario.cluster_info_title)} {selectedClusterId}
                                </ExplainerInfoText>
                            ),
                            children: <OutputClusterView cluster={currCluster}/>,
                        }] : []),
                        ...(currBuilding ? [{
                            key: SidebarResultScope.building,
                            label: `${t(tl.scenario.building_info_title)} ${selectedBuildingId}`,
                            children: <OutputBuildingView building={currBuilding}/>,
                        }] : []),
                    ]}
                />
            </ConfigProvider>
        </div>
    );
};
export default OutputResultWrapper;
