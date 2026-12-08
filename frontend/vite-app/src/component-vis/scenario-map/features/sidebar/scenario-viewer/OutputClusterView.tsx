import React from "react";
import homeHeatingIconUrl from "../../../../../assets/map-icons/home-heating-icon.svg";
import flashThunderIconUrl from "../../../../../assets/map-icons/thunder-bolt-icon.svg";
import {ScenarioClusterOutput} from "../../../../../api-handler/optimization-data-types.ts";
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
    RETROFIT_A_PLUS_COLOR_HEX
} from "../../../../helper/color-helper.ts";

const DONUT_SIZE = 120;
const DONUT_THICKNESS = 15;

interface ClusterInfoViewerProps {
    cluster: ScenarioClusterOutput
}

const OutputClusterView: React.FC<ClusterInfoViewerProps> = ({cluster}) => {

    const {t, tl, numberFormatHelper} = useTranslationContext()

    const opexSegments: DonutChartSegment[] = [
        {
            label: t(tl.scenario.scenario_injection_elec_short),
            value: cluster.costs.elec,
            color: EDGE_ELEC_COLOR_HEX,
            formattedValue: numberFormatHelper(cluster.costs.elec, 2),
        },
        {
            label: t(tl.scenario.scenario_injection_dh_short),
            value: cluster.costs.heat,
            color: EDGE_DH_COLOR_HEX,
            formattedValue: numberFormatHelper(cluster.costs.heat, 2),
        },
    ];

    const capexSegments: DonutChartSegment[] = [
        {
            label: t(tl.scenario.scenario_cost_hp),
            value: cluster.costs.hp,
            color: EDGE_ELEC_COLOR_HEX,
            formattedValue: numberFormatHelper(cluster.costs.hp, 2),
        },
        {
            label: t(tl.scenario.scenario_cost_cable_hc),
            value: cluster.costs.cable_hc,
            color: OUTPUT_COST_CABLE_ELEC_COLOR_HEX,
            formattedValue: numberFormatHelper(cluster.costs.cable_hc, 2),
        },
        {
            label: t(tl.scenario.scenario_cost_dh_install),
            value: cluster.costs.dh_install,
            color: EDGE_DH_COLOR_HEX,
            formattedValue: numberFormatHelper(cluster.costs.dh_install, 2),
        },
        {
            label: t(tl.scenario.scenario_cost_dh),
            value: cluster.costs.dh_connect,
            color: OUTPUT_COST_PIPE_DH_COLOR_HEX,
            formattedValue: numberFormatHelper(cluster.costs.dh_connect, 2),
        },
        {
            label: t(tl.scenario.scenario_cost_retrofit),
            value: cluster.costs.retrofit + cluster.costs.retrofit_fix,
            color: RETROFIT_A_PLUS_COLOR_HEX,
            formattedValue: numberFormatHelper(cluster.costs.retrofit + cluster.costs.retrofit_fix, 2),
        },
    ];

    const peakSegments: DonutChartSegment[] = [
        {
            label: t(tl.scenario.scenario_injection_elec_short),
            value: cluster.cload.elec,
            color: EDGE_ELEC_COLOR_HEX,
            formattedValue: numberFormatHelper(cluster.cload.elec, 2),
        },
        {
            label: t(tl.scenario.scenario_injection_dh_short),
            value: cluster.cload.dh,
            color: EDGE_DH_COLOR_HEX,
            formattedValue: numberFormatHelper(cluster.cload.dh, 2),
        },
    ];

    const consumptionSegments: DonutChartSegment[] = [
        {
            label: t(tl.scenario.scenario_injection_elec_short),
            value: cluster.cconspt.elec,
            color: EDGE_ELEC_COLOR_HEX,
            formattedValue: numberFormatHelper(cluster.cconspt.elec, 2),
        },
        {
            label: t(tl.scenario.scenario_injection_dh_short),
            value: cluster.cconspt.dh,
            color: EDGE_DH_COLOR_HEX,
            formattedValue: numberFormatHelper(cluster.cconspt.dh, 2),
        },
    ];

    const donutSections: {
        key: string,
        heading: React.ReactNode,
        segments: DonutChartSegment[],
        centerValue: string,
        centerUnit: string
    }[] = [
        {
            key: 'consumption',
            heading: t(tl.scenario.cluster_consumption_total),
            segments: consumptionSegments,
            centerValue: numberFormatHelper(cluster.cconspt.elec + cluster.cconspt.dh, 2),
            centerUnit: t(tl.units.gwh_pa),
        },
        {
            key: 'opex',
            heading: <ExplainerTerm term={tl.scenario.cluster_opex} display="icon"/>,
            segments: opexSegments,
            centerValue: numberFormatHelper(cluster.costs.total_opex, 2),
            centerUnit: t(tl.units.m_euro_pa),
        },
        {
            key: 'peak',
            heading: t(tl.scenario.cluster_peak_total),
            segments: peakSegments,
            centerValue: numberFormatHelper(cluster.cload.elec + cluster.cload.dh, 2),
            centerUnit: t(tl.units.mw),
        },
        {
            key: 'capex',
            heading: t(tl.scenario.cluster_capex),
            segments: capexSegments,
            centerValue: numberFormatHelper(cluster.costs.total_capex, 2),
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
                                {Math.round(cluster.t.hp * 100)}%
                            </span>
                        </span>
                        <MarkerBar
                            value={cluster.t.hp * 100}
                            background={`linear-gradient(to right, #D4AC00 0%, #D4AC00 ${cluster.t.hp * 100}%, #C0392B ${cluster.t.hp * 100}%, #C0392B 100%)`}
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
                                {Math.round(cluster.t.dh * 100)}%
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
                            value={cluster.x_retro * 100}
                            background={RETROFIT_PROGRESS_GRADIENT_CSS}
                            valueLabel={`${Math.round(cluster.x_retro * 100)}%`}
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
                {donutSections.map(section => (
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

export default OutputClusterView;
