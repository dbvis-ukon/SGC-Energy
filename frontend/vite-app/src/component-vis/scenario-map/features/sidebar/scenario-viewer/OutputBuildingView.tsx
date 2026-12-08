import React, {useMemo} from "react";
import {ScenarioBuildingOutput} from "../../../../../api-handler/optimization-data-types.ts";
import {useTranslationContext} from "../../../../../translation-handler/translation-context.tsx";
import DonutChart, {DonutChartSegment} from "../../../../charts/DonutChart.tsx";
import MarkerBar from "../../../../charts/MarkerBar.tsx";
import {formatAddress, RETROFIT_PROGRESS_GRADIENT_CSS} from "../../../../helper/display-helper.ts";
import {useBuildingDataContext} from "../../../../../global-data-handler/BuildingDataContext.tsx";
import {BaseDisplayText} from "../../../contexts/interaction/interaction-types.ts";
import {Button, Divider} from "antd";
import {ExplainerTerm} from "../../../../../component-ui/ui-helper/info-icon/ExplainerTerm.tsx";
import {ExplainerInfoText} from "../../../../../component-ui/ui-helper/info-icon/ExplainerInfo.tsx";
import {useLayout} from "../../../../../component-ui/flex-layout/flex-layout-context/layout-hooks.ts";
import {LayoutTab} from "../../../../../component-ui/flex-layout/flex-layout-context/layout-tabs.ts";
import {ToolOutlined} from "@ant-design/icons";
import {
    EDGE_DH_COLOR_HEX,
    EDGE_ELEC_COLOR_HEX,
    OUTPUT_COST_PIPE_DH_COLOR_HEX,
    RETROFIT_A_PLUS_COLOR_HEX
} from "../../../../helper/color-helper.ts";

const DONUT_SIZE = 120;
const DONUT_THICKNESS = 15;

interface ClusterInfoViewerProps {
    building: ScenarioBuildingOutput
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
        addIfMeaningful(building.retrofit_cost + building.retrofit_fix_cost, t(tl.scenario.tooltip_building_retrofit_cost), t(tl.units.euro));
        return newLines
    }, [building, t])


    const measureProgress: BaseDisplayText[] | undefined = useMemo(() => {
        // just name + % applied, no cost/savings breakdown per measure
        return building.measures.map(measure => ({
            label: t(tl.measureLabels[measure.key as keyof typeof tl.measureLabels]),
            value: `${numberFormatHelper(measure.applied * 100, 0)} %`,
        }));
    }, [building, t])


    const opexSegments: DonutChartSegment[] = [
        {
            label: t(tl.scenario.scenario_injection_elec_short),
            value: building.el_cost,
            color: EDGE_ELEC_COLOR_HEX,
            formattedValue: numberFormatHelper(building.el_cost, 0),
        },
        {
            label: t(tl.scenario.scenario_injection_dh_short),
            value: building.h_cost,
            color: EDGE_DH_COLOR_HEX,
            formattedValue: numberFormatHelper(building.h_cost, 0),
        },
    ];

    const capexSegments: DonutChartSegment[] = [
        {
            label: t(tl.scenario.scenario_cost_hp),
            value: building.hp_cost,
            color: EDGE_ELEC_COLOR_HEX,
            formattedValue: numberFormatHelper(building.hp_cost, 0),
        },
        {
            label: t(tl.scenario.scenario_cost_dh),
            value: building.dh_cost,
            color: OUTPUT_COST_PIPE_DH_COLOR_HEX,
            formattedValue: numberFormatHelper(building.dh_cost, 0),
        },
        {
            label: t(tl.scenario.scenario_cost_retrofit),
            value: building.retrofit_cost + building.retrofit_fix_cost,
            color: RETROFIT_A_PLUS_COLOR_HEX,
            formattedValue: numberFormatHelper(building.retrofit_cost + building.retrofit_fix_cost, 0),
        },
    ];

    const consumptionSegments: DonutChartSegment[] = [
        {
            label: t(tl.scenario.scenario_injection_elec_short),
            value: building.conspt_e_kwh_pa,
            color: EDGE_ELEC_COLOR_HEX,
            formattedValue: numberFormatHelper(building.conspt_e_kwh_pa, 0),
        },
        {
            label: t(tl.scenario.scenario_injection_dh_short),
            value: building.conspt_dh_kwh_pa,
            color: EDGE_DH_COLOR_HEX,
            formattedValue: numberFormatHelper(building.conspt_dh_kwh_pa, 0),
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
            heading: t(tl.scenario.building_consumption_total),
            segments: consumptionSegments,
            centerValue: numberFormatHelper(building.conspt_e_kwh_pa + building.conspt_dh_kwh_pa, 0),
            centerUnit: t(tl.units.kwh_pa),
        },
        {
            key: 'opex',
            heading: <ExplainerTerm term={tl.scenario.building_opex} display="icon"/>,
            segments: opexSegments,
            centerValue: numberFormatHelper(building.el_cost + building.h_cost, 0),
            centerUnit: t(tl.units.euro),
        },
        {
            key: 'capex',
            heading: t(tl.scenario.building_capex),
            segments: capexSegments,
            centerValue: numberFormatHelper(building.hp_cost + building.dh_cost + building.retrofit_cost
                + building.retrofit_fix_cost, 0),
            centerUnit: t(tl.units.euro),
        },
    ];

    return (
        <div>
            <div style={{display: "flex", flexDirection: "column", gap: 16, marginBottom: 20}}>
                <div>
                    <div style={{marginTop: '8px', fontWeight: 'bold', color: '#fff'}}>
                        {address
                            ? <ExplainerInfoText info="scenario_building_approximation" variant="warning">{address}</ExplainerInfoText>
                            : t(tl.scenario.building_info_caption)}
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
                            value={building.x_retro_b * 100}
                            background={RETROFIT_PROGRESS_GRADIENT_CSS}
                            valueLabel={`${Math.round(building.x_retro_b * 100)}%`}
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

            <div>
                {measureProgress && measureProgress.length > 0 && (
                    <>
                        <div style={{marginTop: '8px', color: '#fff'}}>
                            {t(tl.scenario.tooltip_measures_group)}:
                        </div>
                        {measureProgress.map(({label, value}, i) => (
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

                        <Divider className="sidebar-divider"/>
                    </>
                )}
            </div>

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
