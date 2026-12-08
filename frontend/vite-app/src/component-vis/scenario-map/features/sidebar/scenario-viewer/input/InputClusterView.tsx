import React from "react";
import {ScenarioClusterInput} from "../../../../../../api-handler/optimization-data-types.ts";
import {useTranslationContext} from "../../../../../../translation-handler/translation-context.tsx";
import DonutChart, {DonutChartSegment} from "../../../../../charts/DonutChart.tsx";
import {
    EDGE_DH_COLOR_HEX,
    EDGE_ELEC_COLOR_HEX,
    OUTPUT_COST_PIPE_DH_COLOR_HEX,
    RETROFIT_A_PLUS_COLOR_HEX
} from "../../../../../helper/color-helper.ts";

const DONUT_SIZE = 120;
const DONUT_THICKNESS = 15;

interface BaseClusterInfoViewerProps {
    cluster: ScenarioClusterInput
}

const InputClusterView: React.FC<BaseClusterInfoViewerProps> = ({cluster}) => {

    const {t, tl, numberFormatHelper} = useTranslationContext()

    const totalDemand = cluster.conspt_e_gwh_pa + cluster.conspt_h_gwh_pa;
    const totalLoad = cluster.load_e_mw + cluster.load_h_mw;
    const totalInvestment = cluster.retrofit_x_max + cluster.retrofit_fix_cost_total + cluster.dh_cost_baseline + cluster.dh_connect_total + cluster.hp_cost_baseline;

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
                    value: cluster.conspt_e_gwh_pa,
                    color: EDGE_ELEC_COLOR_HEX,
                    formattedValue: numberFormatHelper(cluster.conspt_e_gwh_pa, 2),
                },
                {
                    label: t(tl.scenario.scenario_injection_dh_short),
                    value: cluster.conspt_h_gwh_pa,
                    color: EDGE_DH_COLOR_HEX,
                    formattedValue: numberFormatHelper(cluster.conspt_h_gwh_pa, 2),
                },
            ],
            centerValue: numberFormatHelper(totalDemand, 2),
            centerUnit: t(tl.units.gwh_pa),
        },
        {
            key: 'load',
            heading: t(tl.scenario.cluster_peak_total),
            segments: [
                {
                    label: t(tl.scenario.scenario_injection_elec_short),
                    value: cluster.load_e_mw,
                    color: EDGE_ELEC_COLOR_HEX,
                    formattedValue: numberFormatHelper(cluster.load_e_mw, 2),
                },
                {
                    label: t(tl.scenario.scenario_injection_dh_short),
                    value: cluster.load_h_mw,
                    color: EDGE_DH_COLOR_HEX,
                    formattedValue: numberFormatHelper(cluster.load_h_mw, 2),
                },
            ],
            centerValue: numberFormatHelper(totalLoad, 2),
            centerUnit: t(tl.units.mw),
        },
        {
            key: 'investment',
            heading: t(tl.scenario.baseline_group_investment),
            segments: [
                {
                    label: t(tl.scenario.baseline_retrofit_potential),
                    value: cluster.retrofit_x_max + cluster.retrofit_fix_cost_total,
                    color: RETROFIT_A_PLUS_COLOR_HEX,
                    formattedValue: numberFormatHelper(cluster.retrofit_x_max + cluster.retrofit_fix_cost_total, 2),
                },
                {
                    label: t(tl.scenario.scenario_cost_dh_install),
                    value: cluster.dh_cost_baseline,
                    color: EDGE_DH_COLOR_HEX,
                    formattedValue: numberFormatHelper(cluster.dh_cost_baseline, 2),
                },
                {
                    label: t(tl.scenario.scenario_cost_dh),
                    value: cluster.dh_connect_total,
                    color: OUTPUT_COST_PIPE_DH_COLOR_HEX,
                    formattedValue: numberFormatHelper(cluster.dh_connect_total, 2),
                },
                {
                    label: t(tl.scenario.baseline_hp_cost),
                    value: cluster.hp_cost_baseline,
                    color: EDGE_ELEC_COLOR_HEX,
                    formattedValue: numberFormatHelper(cluster.hp_cost_baseline, 2),
                },
            ],
            centerValue: numberFormatHelper(totalInvestment, 2),
            centerUnit: t(tl.units.m_euro_long),
        },
    ];

    return (
        <div>
            <div style={{display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 20}}>
                <span style={{fontSize: 14, color: "#ccc"}}>
                    {t(tl.scenario.baseline_consumers)}
                </span>
                <span style={{fontSize: 15, fontWeight: 600, color: "#fff"}}>
                    {numberFormatHelper(cluster.consumers_per_cluster, 0)} {t(tl.units.pieces)}
                </span>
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

export default InputClusterView;
