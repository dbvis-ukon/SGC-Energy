import React, {useMemo} from "react";

import {ScenarioBuildingInput} from "../../../../../../api-handler/optimization-data-types.ts";
import {useTranslationContext} from "../../../../../../translation-handler/translation-context.tsx";
import {ExplainerTerm} from "../../../../../../component-ui/ui-helper/info-icon/ExplainerTerm.tsx";
import DonutChart, {DonutChartSegment} from "../../../../../charts/DonutChart.tsx";
import {Button} from "antd";
import {ToolOutlined} from "@ant-design/icons";
import {useLayout} from "../../../../../../component-ui/flex-layout/flex-layout-context/layout-hooks.ts";
import {LayoutTab} from "../../../../../../component-ui/flex-layout/flex-layout-context/layout-tabs.ts";
import {
    EDGE_DH_COLOR_HEX,
    EDGE_ELEC_COLOR_HEX,
    OUTPUT_COST_PIPE_DH_COLOR_HEX,
    RETROFIT_A_PLUS_COLOR_HEX
} from "../../../../../helper/color-helper.ts";
import {formatAddress} from "../../../../../helper/display-helper.ts";
import {useBuildingDataContext} from "../../../../../../global-data-handler/BuildingDataContext.tsx";

const DONUT_SIZE = 120;
const DONUT_THICKNESS = 15;


interface ClusterInfoViewerProps {
    building: ScenarioBuildingInput
}

const OutputClusterView: React.FC<ClusterInfoViewerProps> = ({building}) => {

    const {switchToTab} = useLayout()
    const {t, tl, numberFormatHelper} = useTranslationContext()
    const {buildings} = useBuildingDataContext()

    const meta = buildings[String(building.id)]?.meta
    const address = meta && formatAddress(meta.address, t(tl.retroFitSelector.no_address), t(tl.retroFitSelector.extra_building))

    const lines = useMemo(() => {
        const newLines: { label: React.ReactNode, value: string }[] = []
        const addIfMeaningful = (value: number, label: React.ReactNode, unit: string) => {
            if (value > 1) newLines.push({label, value: `${numberFormatHelper(value, 0)} ${unit}`});
        };

        addIfMeaningful(building.conspt_h_kwh_pa,
            <ExplainerTerm term={tl.scenario.baseline_heat_demand} display="icon"/>, t(tl.units.kwh_pa));
        // conspt_e0_kwh_pa, not conspt_e_kwh_pa: the latter now includes the HP's own electricity share (if any), so it
        // would no longer match "baseline household electricity" — conspt_e0_kwh_pa is the household-only baseline on both types
        addIfMeaningful(building.conspt_e0_kwh_pa, t(tl.scenario.tooltip_building_elec_household), t(tl.units.kwh_pa));
        addIfMeaningful(building.conspt_h_kwh_per_sqm,
            <ExplainerTerm term={tl.scenario.tooltip_building_heat_demand_per_sqm} display="icon"/>,
            t(tl.units.kwh_pa_sqm));
        addIfMeaningful(building.retrofit_cost_total + building.retrofit_fix_cost, t(tl.scenario.baseline_retrofit_potential), t(tl.units.euro));
        addIfMeaningful(building.retrofit_savings_kwh_pa, t(tl.scenario.baseline_retrofit_savings), t(tl.units.kwh_pa));
        return newLines
    }, [building, t])


    const totalDemand = building.conspt_e0_kwh_pa + building.conspt_h_kwh_pa;
    const totalInvestment = building.retrofit_cost_total + building.retrofit_fix_cost
        + (building.dh_install_cost ?? 0)
        + (building.dh_connect_cost ?? 0)
        + building.hp_install_cost

    const sections: {
        key: string,
        heading: string,
        segments: DonutChartSegment[],
        centerValue: string,
        centerUnit: string
    }[] = [
        {
            key: 'demand',
            heading: t(tl.scenario.baseline_energy_demand),
            segments: [
                {
                    label: t(tl.scenario.scenario_injection_elec_short),
                    value: building.conspt_e0_kwh_pa,
                    color: EDGE_ELEC_COLOR_HEX,
                    formattedValue: numberFormatHelper(building.conspt_e0_kwh_pa, 0),
                },
                {
                    label: t(tl.scenario.scenario_injection_dh_short),
                    value: building.conspt_h_kwh_pa,
                    color: EDGE_DH_COLOR_HEX,
                    formattedValue: numberFormatHelper(building.conspt_h_kwh_pa, 0),
                },
            ],
            centerValue: numberFormatHelper(totalDemand, 0),
            centerUnit: t(tl.units.kwh_pa),
        },
        {
            key: 'investment',
            heading: t(tl.scenario.baseline_group_investment),
            segments: [
                {
                    label: t(tl.scenario.baseline_retrofit_potential),
                    value: building.retrofit_cost_total + building.retrofit_fix_cost,
                    color: RETROFIT_A_PLUS_COLOR_HEX,
                    formattedValue: numberFormatHelper(building.retrofit_cost_total + building.retrofit_fix_cost, 0),
                },
                {
                    label: t(tl.scenario.scenario_cost_dh_install),
                    value: building.dh_install_cost ?? 0,
                    color: EDGE_DH_COLOR_HEX,
                    formattedValue: numberFormatHelper(building.dh_install_cost, 0),
                },
                {
                    label: t(tl.scenario.scenario_cost_dh),
                    value: building.dh_connect_cost ?? 0,
                    color: OUTPUT_COST_PIPE_DH_COLOR_HEX,
                    formattedValue: numberFormatHelper(building.dh_connect_cost, 0),
                },
                {
                    label: t(tl.scenario.baseline_hp_cost),
                    value: building.hp_install_cost,
                    color: EDGE_ELEC_COLOR_HEX,
                    formattedValue: numberFormatHelper(building.hp_install_cost, 0),
                },
            ],
            centerValue: numberFormatHelper(totalInvestment, 0),
            centerUnit: t(tl.units.euro),
        },
    ];

    return (
        <div>
            <div style={{display: "flex", flexDirection: "column", gap: 16, marginBottom: 20}}>
                <div>
                    <div style={{marginTop: '8px', fontWeight: 'bold', color: '#fff'}}>
                        {address ?? t(tl.scenario.building_info_caption)}
                    </div>
                    {lines?.map(({label, value}, i) => (
                        <div key={i} style={{
                            display: 'grid',
                            gridTemplateColumns: '1fr auto',
                            gap: '8px',
                            margin: '4px 8px 0px 8px',
                        }}>
                            <span style={{color: '#ccc'}}>{label}</span>
                            <span style={{color: '#fff'}}>{value}</span>
                        </div>
                    ))}
                </div>
            </div>

            <div style={{display: "flex", alignItems: "center", marginTop: 2, marginBottom: 5}}>
                <Button
                    className="sidebar-full-btn custom-edit-button"
                    type="primary"
                    icon={<ToolOutlined/>}
                    size="small"
                    onClick={() => {
                        // retrofit calculator will read the currently selected house id
                        switchToTab(LayoutTab.RetrofitCalculator)
                    }}
                >
                    {t(tl.scenario.tooltip_open_retrofit_calculator)}
                </Button>
            </div>


            <div style={{display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))", gap: 16}}>
                {sections.map(section => (
                    <div key={section.key} style={{display: "flex", flexDirection: "column", alignItems: "center"}}>
                        <span style={{
                            fontSize: 14,
                            color: "#ccc",
                            textAlign: "center",
                            marginBottom: 6,
                            whiteSpace: "pre-line"
                        }}>
                            {section.heading}
                        </span>
                        <DonutChart
                            segments={section.segments}
                            centerValue={section.centerValue}
                            centerUnit={section.centerUnit}
                            size={DONUT_SIZE}
                            thickness={DONUT_THICKNESS}
                        />
                    </div>
                ))}
            </div>
        </div>
    )

}

export default OutputClusterView;
