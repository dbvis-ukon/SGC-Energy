import React from "react";
import homeHeatingIconUrl from "../../../../../assets/map-icons/home-heating-icon.svg";
import flashThunderIconUrl from "../../../../../assets/map-icons/thunder-bolt-icon.svg";
import {ScenarioNetworkOutput} from "../../../../../api-handler/optimization-data-types.ts";
import {useTranslationContext} from "../../../../../translation-handler/translation-context.tsx";
import DonutChart, {DonutChartSegment} from "../../../../charts/DonutChart.tsx";
import MarkerBar from "../../../../charts/MarkerBar.tsx";
import {RETROFIT_PROGRESS_GRADIENT_CSS} from "../../../../helper/display-helper.ts";
import {Divider} from "antd";
import {ExplainerTerm} from "../../../../../component-ui/ui-helper/info-icon/ExplainerTerm.tsx";
import {
    EDGE_DH_COLOR_HEX,
    EDGE_ELEC_COLOR_HEX,
    OUTPUT_COST_CABLE_ELEC_COLOR_HEX,
    OUTPUT_COST_PIPE_DH_COLOR_HEX,
    OUTPUT_LSHP_COLOR_HEX,
    OUTPUT_PUMP_OP_COLOR_HEX,
    OUTPUT_TRAFO_COLOR_HEX,
    RETROFIT_A_PLUS_COLOR_HEX
} from "../../../../helper/color-helper.ts";

const DONUT_SIZE = 120;
const DONUT_THICKNESS = 15;

interface ScenarioViewerWrapperProps {
    currScenario: ScenarioNetworkOutput
}

const OutputQuarterView: React.FC<ScenarioViewerWrapperProps> = ({currScenario}) => {

    const {t, tl, numberFormatHelper} = useTranslationContext()

    const totalInjection = currScenario.injconspt.elec + currScenario.injconspt.dh;
    const totalAnnualCost = currScenario.costs.elec + currScenario.costs.heat + currScenario.costs.pump_op;
    const totalExpansionCost = currScenario.costs.trafo + currScenario.costs.cable + currScenario.costs.lshp + currScenario.costs.pipe;
    const totalHouseholdCost = currScenario.costs.hp + currScenario.costs.cable_hc + currScenario.costs.dh_install + currScenario.costs.dh_connect + currScenario.costs.retrofit + currScenario.costs.retrofit_fix;

    const sections: {
        key: string,
        heading: React.ReactNode,
        segments: DonutChartSegment[],
        centerValue: string,
        centerUnit: string
    }[] = [
        {
            key: 'injection',
            heading: t(tl.scenario.scenario_group_injection),
            segments: [
                {
                    label: t(tl.scenario.scenario_injection_elec_short),
                    value: currScenario.injconspt.elec,
                    color: EDGE_ELEC_COLOR_HEX,
                    formattedValue: numberFormatHelper(currScenario.injconspt.elec, 2),
                },
                {
                    label: t(tl.scenario.scenario_injection_dh_short),
                    value: currScenario.injconspt.dh,
                    color: EDGE_DH_COLOR_HEX,
                    formattedValue: numberFormatHelper(currScenario.injconspt.dh, 2),
                },
            ],
            centerValue: numberFormatHelper(totalInjection, 2),
            centerUnit: t(tl.units.gwh_pa),
        },
        {
            key: 'annual',
            heading: <ExplainerTerm term={tl.scenario.scenario_group_annual} display="icon"/>,
            segments: [
                {
                    label: t(tl.scenario.scenario_injection_elec_short),
                    value: currScenario.costs.elec,
                    color: EDGE_ELEC_COLOR_HEX,
                    formattedValue: numberFormatHelper(currScenario.costs.elec, 2),
                },
                {
                    label: t(tl.scenario.scenario_injection_dh_short),
                    value: currScenario.costs.heat,
                    color: EDGE_DH_COLOR_HEX,
                    formattedValue: numberFormatHelper(currScenario.costs.heat, 2),
                },
                {
                    label: t(tl.scenario.scenario_cost_pump_op),
                    value: currScenario.costs.pump_op,
                    color: OUTPUT_PUMP_OP_COLOR_HEX,
                    formattedValue: numberFormatHelper(currScenario.costs.pump_op, 2),
                },
            ],
            centerValue: numberFormatHelper(totalAnnualCost, 2),
            centerUnit: t(tl.units.m_euro_pa),
        },
        {
            key: 'operator',
            heading: t(tl.scenario.scenario_group_operator),
            segments: [
                {
                    label: t(tl.scenario.scenario_cost_trafo),
                    value: currScenario.costs.trafo,
                    color: OUTPUT_TRAFO_COLOR_HEX,
                    formattedValue: numberFormatHelper(currScenario.costs.trafo, 2),
                },
                {
                    label: t(tl.scenario.scenario_cost_cable),
                    value: currScenario.costs.cable,
                    color: OUTPUT_COST_CABLE_ELEC_COLOR_HEX,
                    formattedValue: numberFormatHelper(currScenario.costs.cable, 2),
                },
                {
                    label: t(tl.scenario.scenario_cost_lshp),
                    value: currScenario.costs.lshp,
                    color: OUTPUT_LSHP_COLOR_HEX,
                    formattedValue: numberFormatHelper(currScenario.costs.lshp, 2),
                },
                {
                    label: t(tl.scenario.scenario_cost_pipe),
                    value: currScenario.costs.pipe,
                    color: OUTPUT_COST_PIPE_DH_COLOR_HEX,
                    formattedValue: numberFormatHelper(currScenario.costs.pipe, 2),
                },
            ],
            centerValue: numberFormatHelper(totalExpansionCost, 2),
            centerUnit: t(tl.units.m_euro_long),
        },
        {
            key: 'household',
            heading: t(tl.scenario.scenario_group_household),
            segments: [
                {
                    label: t(tl.scenario.scenario_cost_hp),
                    value: currScenario.costs.hp,
                    color: EDGE_ELEC_COLOR_HEX,
                    formattedValue: numberFormatHelper(currScenario.costs.hp, 2),
                },
                {
                    label: t(tl.scenario.scenario_cost_cable_hc),
                    value: currScenario.costs.cable_hc,
                    color: OUTPUT_COST_CABLE_ELEC_COLOR_HEX,
                    formattedValue: numberFormatHelper(currScenario.costs.cable_hc, 2),
                },
                {
                    label: t(tl.scenario.scenario_cost_dh_install),
                    value: currScenario.costs.dh_install,
                    color: EDGE_DH_COLOR_HEX,
                    formattedValue: numberFormatHelper(currScenario.costs.dh_install, 2),
                },
                {
                    label: t(tl.scenario.scenario_cost_dh),
                    value: currScenario.costs.dh_connect,
                    color: OUTPUT_COST_PIPE_DH_COLOR_HEX,
                    formattedValue: numberFormatHelper(currScenario.costs.dh_connect, 2),
                },
                {
                    label: t(tl.scenario.scenario_cost_retrofit),
                    value: currScenario.costs.retrofit + currScenario.costs.retrofit_fix,
                    color: RETROFIT_A_PLUS_COLOR_HEX,
                    formattedValue: numberFormatHelper(currScenario.costs.retrofit + currScenario.costs.retrofit_fix, 2),
                },
            ],
            centerValue: numberFormatHelper(totalHouseholdCost, 2),
            centerUnit: t(tl.units.m_euro_long),
        },
    ];

    return (
        <div>
            <div style={{display: "flex", flexDirection: "column", gap: 16, marginBottom: 20}}>
                <div>
                    <span style={{
                        fontSize: 13,
                        fontWeight: 'bold',
                        color: "#ccc"
                    }}><ExplainerTerm term={tl.scenario.custom_tech_mix_label} display="icon"/></span>
                    <div style={{display: "flex", alignItems: "center", gap: 8, marginTop: 10}}>
                        <span style={{
                            display: "flex",
                            alignItems: "center",
                            gap: 4,
                            fontSize: 12,
                            color: "#fff",
                            whiteSpace: "nowrap"
                        }}>
                            <img src={flashThunderIconUrl} alt="" style={{width: 20, height: 20}}/>
                            <span style={{
                                display: 'inline-block',
                                width: '4ch',                   // room for "100%"
                                fontVariantNumeric: 'tabular-nums', // all digits same width
                                textAlign: 'left'
                            }}>
                                {Math.round(currScenario.t.hp * 100)}%
                            </span>
                        </span>
                        <MarkerBar
                            value={currScenario.t.hp * 100}
                            background={`linear-gradient(to right, #D4AC00 0%, #D4AC00 ${currScenario.t.hp * 100}%, #C0392B ${currScenario.t.hp * 100}%, #C0392B 100%)`}
                        />
                        <span style={{
                            display: "flex",
                            alignItems: "center",
                            gap: 4,
                            fontSize: 12,
                            color: "#fff",
                            whiteSpace: "nowrap"
                        }}>
                            <span style={{
                                display: 'inline-block',
                                width: '4ch',                   // room for "100%"
                                fontVariantNumeric: 'tabular-nums', // all digits same width
                                textAlign: 'right'
                            }}>
                                {Math.round(currScenario.t.dh * 100)}%
                            </span>
                            <img src={homeHeatingIconUrl} alt="" style={{width: 24, height: 24}}/>
                        </span>
                    </div>
                </div>
                <div>
                    <span style={{
                        fontSize: 13,
                        fontWeight: 'bold',
                        color: "#ccc"
                    }}><ExplainerTerm term={tl.scenario.custom_retrofit_label} display="icon"/></span>
                    <div style={{display: "flex", alignItems: "center", gap: 8, marginTop: 10}}>
                        <span style={{
                            display: "flex",
                            alignItems: "center",
                            gap: 4,
                            fontSize: 12,
                            color: "#fff",
                            whiteSpace: "nowrap"
                        }}>
                            <span style={{width: "20px"}}></span>
                            <span style={{
                                display: 'inline-block',
                                width: '4ch',                   // room for "100%"
                                fontVariantNumeric: 'tabular-nums', // all digits same width
                                textAlign: 'left'
                            }}>
                                0%
                            </span>
                        </span>
                        <MarkerBar
                            value={currScenario.x_retro * 100}
                            background={RETROFIT_PROGRESS_GRADIENT_CSS}
                            valueLabel={`${Math.round(currScenario.x_retro * 100)}%`}
                        />
                        <span style={{
                            display: "flex",
                            alignItems: "center",
                            gap: 4,
                            fontSize: 12,
                            color: "#fff",
                            whiteSpace: "nowrap"
                        }}>
                            <span style={{
                                display: 'inline-block',
                                width: '4ch',                   // room for "100%"
                                fontVariantNumeric: 'tabular-nums', // all digits same width
                                textAlign: 'right'
                            }}>
                                100%
                            </span>
                            <span style={{width: "20px"}}></span>
                        </span>
                    </div>
                </div>
            </div>

            <Divider className="sidebar-divider"/>

            <div style={{display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))", gap: 16}}>
                {sections.map(section => (
                    <div key={section.key} style={{display: "flex", flexDirection: "column", alignItems: "center"}}>
                        <span style={{fontSize: 14, color: "#ccc", textAlign: "center", marginBottom: 6}}>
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

export default OutputQuarterView;
