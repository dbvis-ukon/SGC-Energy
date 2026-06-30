import React, {useMemo, useRef, useState} from "react";
import { RetrofitMeasureSummary, CleanRetrofitCostType, } from "../../../api-handler/optimization-data-types.ts";
import { useTranslationContext } from "../../../translation-handler-context/translation-context.tsx";
import { TranslationPath } from "../../../translation-handler-context/translations.ts";
import '../retrofit.css';
import SingleBarChart, {
    ChartDataVariant,
    ChartRow,
    ChartType,
    TooltipContent
} from "./SingleBarChart.tsx";
import {ColorValueHex} from "../../helper/display-helper.ts";

interface RetrofitSolutionChartProps {
    currSolution: CleanRetrofitCostType;
    sortedMeasures: { key: string; measure: RetrofitMeasureSummary }[];
}

const Y_AXIS_WIDTH = 60;
const COST_COLOR: ColorValueHex = "#3E6FB6"
const ENERGY_COLOR: ColorValueHex = "#5F8FD2"


const RetrofitChartWrapper: React.FC<RetrofitSolutionChartProps> = ({
    sortedMeasures,
}: RetrofitSolutionChartProps) => {

    const { t, tl, numberFormatHelper } = useTranslationContext();
    const containerRef = useRef<HTMLDivElement>(null);

    const defaultTooltipContent: TooltipContent = { visible: false, x: 0, y: 0, row: null }
    const [tooltip, setTooltip] = useState<TooltipContent>(defaultTooltipContent);
    const [cumulative, setCumulative] = useState<boolean>(true);


    // convert to chart specific type
    const VARIANT_FIELD = {
        Cost: 'costs_total',
        Energy: 'savings_energy_year',
    } as const satisfies Record<ChartDataVariant, keyof RetrofitMeasureSummary>;

    const rows: ChartRow[] = useMemo(() => {
        const running: Record<ChartDataVariant, number> = { Cost: 0, Energy: 0 };

        return sortedMeasures.map(({ key, measure }, idx) => {
            const value = {} as Record<ChartDataVariant, Record<ChartType, number>>;

            // split values by variant and accumulation type
            for (const variant of Object.keys(VARIANT_FIELD) as ChartDataVariant[]) {
                const normal = measure[VARIANT_FIELD[variant]] as number;
                running[variant] += normal;
                value[variant] = { Normal: normal, Cumulative: running[variant] };
            }

            return {
                index: idx + 1,
                label: t(`measureLabels.${key}` as TranslationPath),
                value, // combined value, precomputed for easy access
                meta: {
                    amortization: measure.amortization_dh,
                    effectiveSavingsEnergyPerEuro: measure.eff_savings_per_euro,
                    savingsCostEnergy: measure.savings_energy_costs_year_dh,
                    demandEnergySqm: measure.Q_outg_year_per_sqm,
                    savingsEnergyPercent: (measure.savings_total_energy_per_cent * 100),
                },
            };
        });
    }, [sortedMeasures]);


    return (
        <div ref={containerRef} style={{ width: "100%", fontFamily: "inherit", position: "relative" }}>

            {/* Toggle */}
            <div style={{ display: "flex", justifyContent: "flex-end", marginBottom: 8 }}>
                <button
                    onClick={() => setCumulative(c => !c)}
                    style={{
                        fontSize: 12,
                        padding: "4px 10px",
                        borderRadius: 999,
                        border: "1.5px solid var(--color-border-secondary)",
                        // FIX: Ensure a fallback solid background if CSS variables are semi-transparent
                        background: "rgba(255, 255, 255, 0.25)",
                        color: "var(--color-text-primary)",
                        cursor: "pointer",
                        fontWeight: 600,
                        boxShadow: "0 2px 6px rgba(0,0,0,0.15)",
                        transition: "background 0.2s, transform 0.1s",
                        // FIX: Add z-index and backdrop blur if the background has alpha transparency
                        zIndex: 5,
                        position: "relative",
                        backdropFilter: "blur(16px)", 
                        WebkitBackdropFilter: "blur(16px)",
                    }}
                    onMouseEnter={e => (e.currentTarget.style.transform = "scale(1.04)")}
                    onMouseLeave={e => (e.currentTarget.style.transform = "scale(1)")}
                >
                    {cumulative ? t(tl.retroFitResult.chart_toggle_single) : t(tl.retroFitResult.chart_toggle_cumulative)}
                </button>
            </div>

            <div style={{
                overflowX: "auto",
                WebkitOverflowScrolling: "touch", // smooth scroll on iOS
                paddingBottom: "12px",
            }}>
                {/* Inner vis container — sized to content, centered */}
                <div style={{
                    minWidth: "fit-content",
                    maxWidth: 500, // or whatever your natural chart width is
                    margin: "0 auto",
                }}>

                    {/* Title top */}
                    <div style={{
                        fontSize: 13,
                        fontWeight: 1000,
                        color: "var(--color-text-secondary)",
                        textAlign: "center",
                        marginBottom: 20
                    }}>
                        {t(tl.retroFitResult.chart_costs_title)}&nbsp;({t(tl.units.euro)})
                    </div>

                    {/* Cost chart — bars grow up */}
                    <SingleBarChart
                        containerRef={containerRef}
                        rows={rows}
                        chartType={cumulative ? "Cumulative" : "Normal"}
                        dataVariant={"Cost"}
                        setTooltip={setTooltip}
                        y_axis_width={Y_AXIS_WIDTH}
                        color={COST_COLOR}
                        growDown={false}
                    />

                    {/* Shared x-axis */}
                    <div style={{ display: "flex" }}>
                        <div style={{ width: Y_AXIS_WIDTH, flexShrink: 0 }} />
                        <div style={{
                            flex: 1,
                            borderTop: "1.5px solid var(--color-border-primary)",
                            overflowX: "hidden",
                        }} />
                    </div>

                    {/* Savings chart — bars grow down */}
                    <SingleBarChart
                        containerRef={containerRef}
                        rows={rows}
                        chartType={cumulative ? "Cumulative" : "Normal"}
                        dataVariant={"Energy"}
                        setTooltip={setTooltip}
                        y_axis_width={Y_AXIS_WIDTH}
                        color={ENERGY_COLOR}
                        growDown={true}
                    />

                    {/* Title bottom */}
                    <div style={{
                        fontSize: 13,
                        fontWeight: 1000,
                        color: "var(--color-text-secondary)",
                        textAlign: "center",
                        marginTop: 20
                    }}>
                        {t(tl.retroFitResult.chart_savings_title)}&nbsp;({t(tl.units.kwh_pa)})
                    </div>



                    {/*/!* Legend *!/*/}
                    {/*<div style={{*/}
                    {/*    marginTop: 20,*/}
                    {/*    paddingTop: 16,*/}
                    {/*    borderTop: "0.5px solid var(--color-border-tertiary)",*/}
                    {/*    display: "grid",*/}
                    {/*    gridTemplateRows: `repeat(${Math.ceil(rows.length / 2)}, auto)`,*/}
                    {/*    gridAutoFlow: "column",*/}
                    {/*    gap: "6px 24px",*/}
                    {/*}}>*/}
                    {/*    {rows.map((row) => (*/}
                    {/*        <div key={row.index} style={{*/}
                    {/*            display: "flex",*/}
                    {/*            alignItems: "flex-start",*/}
                    {/*            gap: 6,*/}
                    {/*            fontSize: 12,*/}
                    {/*            color: "var(--color-text-secondary)",*/}
                    {/*        }}>*/}
                    {/*            <span style={{*/}
                    {/*                flexShrink: 0,*/}
                    {/*                fontWeight: 600,*/}
                    {/*                color: "var(--color-text-primary)",*/}
                    {/*                minWidth: 16,*/}
                    {/*            }}>*/}
                    {/*                {row.index}.*/}
                    {/*            </span>*/}
                    {/*            <span>{row.label}</span>*/}
                    {/*        </div>*/}
                    {/*    ))}*/}
                    {/*</div>*/}

                    {/* Tooltip */}
                    {tooltip.visible && tooltip.row && (
                        <div style={{
                            position: "absolute",
                            left: tooltip.x + 16,
                            top: tooltip.y - 10,
                            // FIX: Add solid fallback color (#fff or your dark theme equivalent)
                            background: "rgba(255, 255, 255, 0.4)",
                            border: "0.5px solid var(--color-border-secondary)",
                            borderRadius: "8px",
                            padding: "6px 10px",
                            fontSize: 13,
                            lineHeight: 1.7,
                            pointerEvents: "none",
                            whiteSpace: "nowrap",
                            zIndex: 2000, // 1000 is default
                            color: "var(--color-text-primary)",
                            boxShadow: "0 4px 12px rgba(0,0,0,0.15)", // Added depth to separate it from background
                            backdropFilter: "blur(12px)",
                            WebkitBackdropFilter: "blur(12px)",
                        }}>
                            <div style={{ fontWeight: 500, marginBottom: 4 }}>
                                {tooltip.row.index}. {tooltip.row.label}
                            </div>
                            <div style={{
                                display: "grid",
                                gridTemplateColumns: "auto auto",
                                columnGap: 12,
                                rowGap: 2,
                            }}>
                                {[
                                    {
                                        label: t(cumulative ? tl.retroFitResult.cost_cumulative : tl.retroFitResult.cost_total),
                                        value: numberFormatHelper(tooltip.row.value["Cost"][cumulative ? "Cumulative" : "Normal"], 0),
                                        unit: t(tl.units.euro),
                                    },
                                    {
                                        label: t(tl.retroFitResult.saving_energy),
                                        value: numberFormatHelper(tooltip.row.value["Energy"][cumulative ? "Cumulative" : "Normal"], 0),
                                        unit: t(tl.units.kwh_pa),
                                    },
                                    {
                                        label: t(tl.retroFitResult.specific_demand_short),
                                        value: numberFormatHelper(tooltip.row.meta.demandEnergySqm, 2),
                                        unit: t(tl.units.kwh_pa_sqm),
                                    },
                                    {
                                        label: t(tl.retroFitResult.saving_energy_pct),
                                        value: numberFormatHelper(tooltip.row.meta.savingsEnergyPercent, 2),
                                        unit: t(tl.units.percent),
                                    },
                                    {
                                        label: t(tl.retroFitResult.amortization),
                                        value: numberFormatHelper(tooltip.row.meta.amortization, 1),
                                        unit: t(tl.units.years),
                                    },
                                ].map((item, i) => (
                                    <React.Fragment key={i}>
                                        <span style={{ color: "var(--color-text-secondary)" }}>
                                            {item.label}
                                        </span>
                                        <strong style={{ textAlign: "right" }}>
                                            {item.value}
                                            &nbsp;
                                            {item.unit}
                                        </strong>
                                    </React.Fragment>
                                ))}
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
};

export default RetrofitChartWrapper;