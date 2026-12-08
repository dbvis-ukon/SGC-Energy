import React from "react";
import {ScenarioNetworkInput} from "../../../../../../api-handler/optimization-data-types.ts";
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

interface BaseStateViewerWrapperProps {
    baseState: ScenarioNetworkInput
}

const InputQuarterView: React.FC<BaseStateViewerWrapperProps> = ({baseState}) => {

    const {t, tl, numberFormatHelper} = useTranslationContext()

    const {summary} = baseState

    const totalDemand = summary.conspt.elec + summary.conspt.dh;
    const totalLoad = summary.load.elec + summary.load.dh;
    const totalInvestment = summary.retrofit_cost_total + summary.retrofit_fix_cost_total + summary.dh_cost_total + summary.dh_connect_total + summary.hp_cost_total;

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
                    value: summary.conspt.elec,
                    color: EDGE_ELEC_COLOR_HEX,
                    formattedValue: numberFormatHelper(summary.conspt.elec, 2),
                },
                {
                    label: t(tl.scenario.scenario_injection_dh_short),
                    value: summary.conspt.dh,
                    color: EDGE_DH_COLOR_HEX,
                    formattedValue: numberFormatHelper(summary.conspt.dh, 2),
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
                    value: summary.load.elec,
                    color: EDGE_ELEC_COLOR_HEX,
                    formattedValue: numberFormatHelper(summary.load.elec, 2),
                },
                {
                    label: t(tl.scenario.scenario_injection_dh_short),
                    value: summary.load.dh,
                    color: EDGE_DH_COLOR_HEX,
                    formattedValue: numberFormatHelper(summary.load.dh, 2),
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
                    value: summary.retrofit_cost_total + summary.retrofit_fix_cost_total,
                    color: RETROFIT_A_PLUS_COLOR_HEX,
                    formattedValue: numberFormatHelper(summary.retrofit_cost_total + summary.retrofit_fix_cost_total, 2),
                },
                {
                    label: t(tl.scenario.scenario_cost_dh_install),
                    value: summary.dh_cost_total,
                    color: EDGE_DH_COLOR_HEX,
                    formattedValue: numberFormatHelper(summary.dh_cost_total, 2),
                },
                {
                    label: t(tl.scenario.scenario_cost_dh),
                    value: summary.dh_connect_total,
                    color: OUTPUT_COST_PIPE_DH_COLOR_HEX,
                    formattedValue: numberFormatHelper(summary.dh_connect_total, 2),
                },
                {
                    label: t(tl.scenario.baseline_hp_cost),
                    value: summary.hp_cost_total,
                    color: EDGE_ELEC_COLOR_HEX,
                    formattedValue: numberFormatHelper(summary.hp_cost_total, 2),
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
                    {numberFormatHelper(summary.n_consumers, 0)} {t(tl.units.pieces)}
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

export default InputQuarterView;
