import React, {useMemo} from "react";
import {ConfigProvider, Tabs} from 'antd';
import InputQuarterView from "./InputQuarterView.tsx";
import InputClusterView from "./InputClusterView.tsx";
import InputBuildingView from "./InputBuildingView.tsx";
import {ScenarioNetworkInput} from "../../../../../../api-handler/optimization-data-types.ts";
import {useTranslationContext} from "../../../../../../translation-handler/translation-context.tsx";
import {SidebarResultScope} from "../../sidebar-view-helper.ts";


export interface BaseStateResultSectionProps {
    currBaseState: ScenarioNetworkInput,
    selectedClusterId: string | null,
    selectedBuildingId: string | null,
    activeResultTab: SidebarResultScope,
    setActiveResultTab: (newSidebarResultScope: SidebarResultScope) => void
}


const InputResultWrapper: React.FC<BaseStateResultSectionProps> = (
    {
        currBaseState,
        selectedClusterId,
        selectedBuildingId,
        activeResultTab,
        setActiveResultTab,
    }) => {

    const {t, tl} = useTranslationContext();

    const currCluster = useMemo(() => {
        return currBaseState.clusters.find(c => String(c.id) === selectedClusterId);
    }, [currBaseState, selectedClusterId]);

    const currBuilding = useMemo(() => {
        return currBaseState.buildings.find(c => String(c.id) === selectedBuildingId);
    }, [currBaseState, selectedBuildingId]);

    return (
        <div className="mt-5">
            <div style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "baseline",
                marginBottom: 16
            }}>
                    <span style={{fontSize: 15, fontWeight: 600, color: "#fff"}}>
                        {t(tl.scenario.scenario_cost_total)}
                    </span>
                <span style={{fontSize: 15, fontWeight: 600, color: "#fff"}}>
                        {"–"}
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
                            label: t(tl.scenario.baseline_overview_heading),
                            children: <InputQuarterView baseState={currBaseState}/>,
                        },
                        ...(currCluster ? [{
                            key: SidebarResultScope.cluster,
                            label: `${t(tl.scenario.cluster_info_title)}`,
                            children: <InputClusterView cluster={currCluster}/>,
                        }] : []),
                        ...(currBuilding ? [{
                            key: SidebarResultScope.building,
                            label: `${t(tl.scenario.building_info_title)} ${selectedBuildingId}`,
                            children: <InputBuildingView building={currBuilding}/>,
                        }] : []),
                    ]}
                />
            </ConfigProvider>
        </div>
    );
};
export default InputResultWrapper;
