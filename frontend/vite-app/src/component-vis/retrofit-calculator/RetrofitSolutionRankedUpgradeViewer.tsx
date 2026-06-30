import {Collapse, Tag, Row, Col, InputNumber, Space} from "antd";
import {getEnergyDemandColor, getEnergyTextColor} from "../helper/display-helper.ts";
import { RightOutlined } from "@ant-design/icons";
import {RetrofitMeasureSummary} from "../../api-handler/optimization-data-types.ts";
import React, {useEffect, useRef, useState} from "react";
import {useTranslationContext} from "../../translation-handler-context/translation-context.tsx";

interface MeasureCollapseProps {
    sortedMeasures: { key: string; measure: RetrofitMeasureSummary }[];
}

const LABEL_BREAKPOINTS = [
    { minWidth: 850, cols: ["consumption", "saving", "costs", "amortization"] },
    { minWidth: 700, cols: ["consumption", "saving", "costs"] },
    { minWidth: 450, cols: ["consumption", "costs"] },
    { minWidth: 0,   cols: ["consumption"] },
];

const RankedUpgradeViewer: React.FC<MeasureCollapseProps> = ({ sortedMeasures }) => {

    const { t, tl, numberFormatHelper } = useTranslationContext();

    //console.log("rerender_RankedList")
    const containerRef = useRef<HTMLDivElement>(null);
    const [labelWidth, setLabelWidth] = useState(0);

    useEffect(() => {
        if (!containerRef.current) return;
        const observer = new ResizeObserver(([entry]) => {
            setLabelWidth(entry.contentRect.width);
        });
        observer.observe(containerRef.current);
        return () => observer.disconnect();
    }, []);

    const visibleCols = LABEL_BREAKPOINTS
        .find(bp => labelWidth >= bp.minWidth)?.cols ?? [];

    const childColSpan = labelWidth < 400 ? 24 : labelWidth < 650 ? 12 : 8;

    const measureItems = sortedMeasures.map(({ key, measure }, index) => {
        const label = t(tl.measureLabels[key as keyof typeof tl.measureLabels]);
        const savingsPct = (measure.savings_total_energy_per_cent * 100);

        return {
            key,
            label: (
                <Row align="middle" gutter={16} style={{ width: "100%" }}>
                    {/* Rank badge */}
                    <Col>
                        <Tag color="blue" style={{ minWidth: 28, textAlign: "center" }}>
                            #{index + 1}
                        </Tag>
                    </Col>

                    {/* Measure name */}
                    <Col flex="120px">
                        <span style={{ fontWeight: 600, display: "block", wordBreak: "normal" }}>
                            {label}
                        </span>
                    </Col>

                    <Col flex="auto">
                        <Row gutter={24} wrap={false}>
                            {visibleCols.includes("consumption") &&
                                <Col flex="190px">
                                    <span style={{ fontSize: 12, color: "#888" }}>
                                        {t(tl.retroFitResult.specific_demand)}
                                    </span>
                                    <br/>
                                    <span style={{
                                        background: getEnergyDemandColor(measure.Q_outg_year_per_sqm),
                                        color: getEnergyTextColor(getEnergyDemandColor(measure.Q_outg_year_per_sqm)),
                                        padding: "2px 8px",
                                        borderRadius: "999px",
                                        fontWeight: 500,
                                        display: "inline-block",
                                    }}>
                                        {numberFormatHelper(measure.Q_outg_year_per_sqm, 2)} {t(tl.units.kwh_pa_sqm)}
                                    </span>
                                </Col>
                            }
                            {visibleCols.includes("saving") &&
                                <Col flex="180px">
                                    <span style={{ fontSize: 12, color: "#888" }}>
                                        {t(tl.retroFitResult.saving_energy)}
                                    </span>
                                    <br/>
                                    <span style={{ fontWeight: 500 }}>
                                        {numberFormatHelper(savingsPct, 2)}
                                        &nbsp;
                                        {t(tl.units.percent)}
                                    </span>
                                </Col>
                            }
                            {visibleCols.includes("amortization") &&
                                <Col flex="150px">
                                    <span style={{ fontSize: 12, color: "#888" }}>
                                        {t(tl.retroFitResult.amortization)}
                                    </span>
                                    <br/>
                                    <span style={{ fontWeight: 500 }}>
                                        {numberFormatHelper(measure.amortization_dh, 1)}
                                        &nbsp;
                                        {t(tl.units.years)}
                                    </span>
                                </Col>
                            }
                            {visibleCols.includes("costs") &&
                                <Col flex="150px">
                                    <span style={{ fontSize: 12, color: "#888" }}>
                                        {t(tl.retroFitResult.costs_renovation)}
                                    </span>
                                    <br/>
                                    <span style={{ fontWeight: 500 }}>
                                        {numberFormatHelper(measure.costs_total, 2)}
                                        &nbsp;
                                        {t(tl.units.euro)}
                                    </span>
                                </Col>
                            }
                        </Row>
                    </Col>
                </Row>
            ),
            children: (
                <Row gutter={[16, 24]}>
                    <Col span={childColSpan}>
                        <span style={{ fontSize: 13, color: "#888" }}>
                            {t(tl.retroFitResult.specific_demand)}
                        </span>
                        <Space.Compact style={{ width: "100%", minWidth: "160px" }}>
                            <InputNumber
                                value={measure.Q_outg_year_per_sqm}
                                readOnly
                                tabIndex={-1}
                                style={{ width: "100%" }}
                                formatter={(value) => numberFormatHelper(value, 2)}
                            />
                            <Space.Addon style={{ display: "flex", justifyContent: "center", alignItems: "center", whiteSpace: "nowrap" }}>
                                {t(tl.units.kwh_pa_sqm)}
                            </Space.Addon>
                        </Space.Compact>
                    </Col>
                    <Col span={childColSpan}>
                        <span style={{ fontSize: 13, color: "#888" }}>
                            {t(tl.retroFitResult.demand)}
                        </span>
                        <Space.Compact style={{ width: "100%", minWidth: "160px" }}>
                            <InputNumber
                                value={measure.Q_outg_year}
                                readOnly
                                tabIndex={-1}
                                style={{ width: "100%" }}
                                formatter={(value) => numberFormatHelper(value, 2)}
                            />
                            <Space.Addon style={{ display: "flex", justifyContent: "center", alignItems: "center", whiteSpace: "nowrap" }}>
                                {t(tl.units.kwh_pa)}
                            </Space.Addon>
                        </Space.Compact>
                    </Col>
                    <Col span={childColSpan}>
                        <span style={{ fontSize: 13, color: "#888" }}>
                            {t(tl.retroFitResult.saving_energy)}
                        </span>
                        <Space.Compact style={{ width: "100%", minWidth: "160px" }}>
                            <InputNumber
                                value={measure.savings_energy_year}
                                readOnly
                                tabIndex={-1}
                                style={{ width: "100%" }}
                                formatter={(value) => numberFormatHelper(value, 2)}
                            />
                            <Space.Addon style={{ display: "flex", justifyContent: "center", alignItems: "center", whiteSpace: "nowrap" }}>
                                {t(tl.units.kwh_pa)}
                            </Space.Addon>
                        </Space.Compact>
                    </Col>
                    <Col span={childColSpan}>
                        <span style={{ fontSize: 13, color: "#888" }}>
                            {t(tl.retroFitResult.saving_energy)}
                        </span>
                        <Space.Compact style={{ width: "100%", minWidth: "160px" }}>
                            <InputNumber
                                value={savingsPct}
                                readOnly
                                tabIndex={-1}
                                style={{ width: "100%" }}
                                formatter={(value) => numberFormatHelper(value, 1)}
                            />
                            <Space.Addon style={{ display: "flex", justifyContent: "center", alignItems: "center", whiteSpace: "nowrap" }}>
                                {t(tl.units.percent)}
                            </Space.Addon>
                        </Space.Compact>
                    </Col>
                    <Col span={childColSpan}>
                        <span style={{ fontSize: 13, color: "#888" }}>
                            {t(tl.retroFitResult.amortization_excl_fix)}
                        </span>
                        <Space.Compact style={{ width: "100%", minWidth: "160px" }}>
                            <InputNumber
                                value={measure.amortization_dh}
                                readOnly
                                tabIndex={-1}
                                style={{ width: "100%" }}
                                formatter={(value) => numberFormatHelper(value, 1)}
                            />
                            <Space.Addon style={{ display: "flex", justifyContent: "center", alignItems: "center", whiteSpace: "nowrap" }}>
                                {t(tl.units.years)}
                            </Space.Addon>
                        </Space.Compact>
                    </Col>
                    {/* TODO: costs_per_sqm removed from API — reactivate when A_living is passed as prop
                    <Col span={childColSpan}>
                        <span style={{ fontSize: 13, color: "#888" }}>
                            {t(tl.retroFitResult.cost_sqm_short)}
                        </span>
                        <Space.Compact style={{ width: "100%", minWidth: "160px" }}>
                            <InputNumber
                                value={measure.costs_per_sqm}
                                readOnly
                                tabIndex={-1}
                                style={{ width: "100%" }}
                                formatter={(value) => {
                                    return numberFormatHelper(value, 2)
                                }}
                            />
                            <Space.Addon style={{ display: "flex", justifyContent: "center", alignItems: "center", whiteSpace: "nowrap" }}>
                                {t(tl.units.euro_sqm)}
                            </Space.Addon>
                        </Space.Compact>
                    </Col>
                    */}
                    <Col span={childColSpan}>
                        <span style={{ fontSize: 13, color: "#888" }}>
                            {t(tl.retroFitResult.costs_renovation_excl_fix)}
                        </span>
                        <Space.Compact style={{ width: "100%", minWidth: "160px" }}>
                            <InputNumber
                                value={measure.costs_total}
                                readOnly
                                tabIndex={-1}
                                style={{ width: "100%" }}
                                formatter={(value) => numberFormatHelper(value, 2)}
                            />
                            <Space.Addon style={{ display: "flex", justifyContent: "center", alignItems: "center", whiteSpace: "nowrap" }}>
                                {t(tl.units.euro)}
                            </Space.Addon>
                        </Space.Compact>
                    </Col>
                    <Col span={childColSpan}>
                        <span style={{ fontSize: 13, color: "#888" }}>
                            {t(tl.retroFitResult.cost_efficiency)}
                        </span>
                        <Space.Compact style={{ width: "100%", minWidth: "160px" }}>
                            <InputNumber
                                value={measure.eff_savings_per_euro ?? undefined}
                                readOnly
                                tabIndex={-1}
                                style={{ width: "100%" }}
                                formatter={(value) => numberFormatHelper(value, 2)}
                            />
                            <Space.Addon style={{ display: "flex", justifyContent: "center", alignItems: "center", whiteSpace: "nowrap" }}>
                                {t(tl.units.kwh_euro)}
                            </Space.Addon>
                        </Space.Compact>
                    </Col>
                </Row>
            ),
        };
    });

    return (
        <div ref={containerRef} className="CollapseContainer" style={{ overflowX: "auto" }}>
            <Collapse
                accordion={false}
                items={measureItems}
                style={{background: "#add8f60f" }}
                expandIconPlacement="end"
                expandIcon={({ isActive }) => (
                    <RightOutlined
                        rotate={isActive ? 90 : 0}
                        style={{
                            marginTop: "20px",
                            fontSize: 24,
                            display: "flex",
                            alignSelf: "center"
                        }}
                    />
                )}
            />
        </div>
    );
};

export default RankedUpgradeViewer;