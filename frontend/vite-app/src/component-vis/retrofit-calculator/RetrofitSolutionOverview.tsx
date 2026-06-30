import {CleanRetrofitCostType} from "../../api-handler/optimization-data-types.ts";
import {getEnergyDemandColor, getEnergyTextColor} from "../helper/display-helper.ts";
import React, {useEffect, useRef, useState} from "react";
import {useTranslationContext} from "../../translation-handler-context/translation-context.tsx";
import {Collapse, Row, Col, Space, InputNumber} from "antd";
import {RightOutlined} from "@ant-design/icons";


interface RetrofitSolutionOverviewProps {
    currSolution: CleanRetrofitCostType | undefined
}


const LABEL_BREAKPOINTS = [
    { minWidth: 750, cols: ["specific_demand", "demand", "amortization", "costs"] },
    { minWidth: 630, cols: ["specific_demand", "demand", "costs"] },
    { minWidth: 450, cols: ["specific_demand", "costs"] },
    { minWidth: 0,   cols: ["specific_demand"] },
];


const RetrofitSolutionOverview: React.FC<RetrofitSolutionOverviewProps> = (
    {
       currSolution,
    }: RetrofitSolutionOverviewProps
) => {

    const { t, tl, numberFormatHelper } = useTranslationContext();

    const containerRef = useRef<HTMLDivElement>(null);
    const [visibleCols, setVisibleCols] = useState<string[]>(["specific_demand", "demand", "amortization", "costs"]);
    const [containerWidth, setContainerWidth] = useState(0);

    useEffect(() => {
        if (!containerRef.current) return;

        const observer = new ResizeObserver(([entry]) => {
            const w = entry.contentRect.width;
            setContainerWidth(w);
            setVisibleCols(LABEL_BREAKPOINTS
                .find(bp => w >= bp.minWidth)?.cols ?? []
            )
        });
        observer.observe(containerRef.current);
        return () => observer.disconnect();
    }, [containerRef, currSolution]);

    const childColSpan = containerWidth < 400 ? 24 : containerWidth < 650 ? 12 : 8;


    const newItems = [0].map(() => {
        if (!currSolution) return {}
        return {
            key: 0,
            label: (
                <Row align="middle" gutter={16} style={{ width: "100%" }}>
                    <Col flex="120px">
                        <span style={{ fontWeight: 600, display: "block", wordBreak: "normal" }}>
                            {t(tl.retroFitResult.new)}
                        </span>
                    </Col>
                    <Col flex="auto">
                        <Row gutter={24} wrap={false}>
                            {visibleCols.includes("specific_demand") &&
                                <Col flex="190px">
                                    <span style={{ fontSize: 12, color: "#888" }}>
                                        {t(tl.retroFitResult.specific_demand)}
                                    </span>
                                    <br />
                                    <span style={{
                                        background: getEnergyDemandColor(currSolution.new.Q_outg_year_per_sqm),
                                        color: getEnergyTextColor(getEnergyDemandColor(currSolution.new.Q_outg_year_per_sqm)),
                                        padding: "2px 8px",
                                        borderRadius: "999px",
                                        fontWeight: 500,
                                        display: "inline-block",
                                    }}>
                                        {numberFormatHelper(currSolution.new.Q_outg_year_per_sqm, 2)} {t(tl.units.kwh_pa_sqm)}
                                    </span>
                                </Col>
                            }
                            {visibleCols.includes("demand") &&
                                <Col flex="150px">
                                    <span style={{ fontSize: 12, color: "#888" }}>
                                        {t(tl.retroFitResult.demand)}
                                    </span>
                                    <br />
                                    <span style={{ fontWeight: 500 }}>
                                        {numberFormatHelper(currSolution.new.Q_outg_year, 1)}
                                        {" "}
                                        {t(tl.units.kwh_pa)}
                                    </span>
                                </Col>
                            }
                            {visibleCols.includes("amortization") &&
                                <Col flex="130px">
                                    <span style={{ fontSize: 12, color: "#888" }}>
                                        {t(tl.retroFitResult.amortization)}
                                    </span>
                                    <br />
                                    <span style={{ fontWeight: 500 }}>
                                        {numberFormatHelper(currSolution.new.amortization_dh, 1)}
                                        {" "}
                                        {t(tl.units.years)}
                                    </span>
                                </Col>
                            }
                            {visibleCols.includes("costs") &&
                                <Col flex="130px">
                                    <span style={{ fontSize: 12, color: "#888" }}>
                                        {t(tl.retroFitResult.costs_renovation)}
                                    </span>
                                    <br />
                                    <span style={{ fontWeight: 500 }}>
                                        {numberFormatHelper(currSolution.new.costs_total, 2)}
                                        {" "}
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
                                value={currSolution.new.Q_outg_year_per_sqm}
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
                                value={currSolution.new.Q_outg_year}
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
                                value={currSolution.new.savings_energy_year}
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
                            {t(tl.retroFitResult.saving_costs_pa)}
                        </span>
                        <Space.Compact style={{ width: "100%", minWidth: "160px" }}>
                            <InputNumber
                                value={currSolution.new.savings_energy_costs_year_dh}
                                readOnly
                                tabIndex={-1}
                                style={{ width: "100%" }}
                                formatter={(value) => numberFormatHelper(value, 2)}
                            />
                            <Space.Addon style={{ display: "flex", justifyContent: "center", alignItems: "center", whiteSpace: "nowrap" }}>
                                {t(tl.units.euro_year_short)}
                            </Space.Addon>
                        </Space.Compact>
                    </Col>
                    <Col span={childColSpan}>
                        <span style={{ fontSize: 13, color: "#888" }}>
                            {t(tl.retroFitResult.amortization_incl_fix)}
                        </span>
                        <Space.Compact style={{ width: "100%", minWidth: "160px" }}>
                            <InputNumber
                                value={currSolution.new.amortization_dh}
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
                    <Col span={childColSpan}>
                        <span style={{ fontSize: 13, color: "#888" }}>
                            {t(tl.retroFitResult.costs_renovation_incl_fix)}
                        </span>
                        <Space.Compact style={{ width: "100%", minWidth: "160px" }}>
                            <InputNumber
                                value={currSolution.new.costs_total}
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
                            {t(tl.retroFitResult.cost_fixed)}
                        </span>
                        <Space.Compact style={{ width: "100%", minWidth: "160px" }}>
                            <InputNumber
                                value={currSolution.fix.costs_total}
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
                </Row>
            ),
        };
    });

    const oldItems = [0].map(() => {
        if (!currSolution) return {}
        return {
            key: 0,
            label: (
                <Row align="middle" gutter={16} style={{ width: "100%" }}>
                    <Col flex="120px">
                        <span style={{ fontWeight: 600, display: "block", wordBreak: "normal" }}>
                            {t(tl.retroFitResult.old)}
                        </span>
                    </Col>
                    <Col flex="auto">
                        <Row gutter={24} wrap={false}>
                            {visibleCols.includes("specific_demand") &&
                                <Col flex="190px">
                                    <span style={{ fontSize: 12, color: "#888" }}>
                                        {t(tl.retroFitResult.specific_demand)}
                                    </span>
                                    <br />
                                    <span style={{
                                        background: getEnergyDemandColor(currSolution.old.Q_outg_year_per_sqm),
                                        color: getEnergyTextColor(getEnergyDemandColor(currSolution.old.Q_outg_year_per_sqm)),
                                        padding: "2px 8px",
                                        borderRadius: "999px",
                                        fontWeight: 500,
                                        display: "inline-block",
                                    }}>
                                        {numberFormatHelper(currSolution.old.Q_outg_year_per_sqm, 2)} {t(tl.units.kwh_pa_sqm)}
                                    </span>
                                </Col>
                            }
                            {visibleCols.includes("demand") &&
                                <Col flex="150px">
                                    <span style={{ fontSize: 12, color: "#888" }}>
                                        {t(tl.retroFitResult.demand)}
                                    </span>
                                    <br />
                                    <span style={{ fontWeight: 500 }}>
                                        {numberFormatHelper(currSolution.old.Q_outg_year, 2)}
                                        {" "}
                                        {t(tl.units.kwh_pa)}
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
                                value={currSolution.old.Q_outg_year_per_sqm}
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
                                value={currSolution.old.Q_outg_year}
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
                </Row>
            ),
        };
    });



    return (
        <div ref={containerRef} className="CollapseContainer" style={{ overflowX: "auto" }}>
            <Collapse
                accordion={false}
                items={oldItems}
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
            <Collapse
                accordion={false}
                items={newItems}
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
    )
}

export default RetrofitSolutionOverview;