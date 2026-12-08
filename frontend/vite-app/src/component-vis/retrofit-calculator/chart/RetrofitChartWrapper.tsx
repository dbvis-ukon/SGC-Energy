import React, {useMemo, useState} from "react";
import {CleanRetrofitOutput, RetrofitMeasureSummary,} from "../../../api-handler/optimization-data-types.ts";

import '../retrofit.css';
import SingleBarChart, {ChartDataVariant, ChartRow, ChartType} from "./SingleBarChart.tsx";
import {ColorValueHex} from "../../helper/display-helper.ts";
import {useTranslationContext} from "../../../translation-handler/translation-context.tsx";
import {TranslationPath} from "../../../translation-handler/translations.ts";
import {ExplainerTerm} from "../../../component-ui/ui-helper/info-icon/ExplainerTerm.tsx";

interface RetrofitSolutionChartProps {
    currSolution: CleanRetrofitOutput;
    sortedMeasures: { key: string; measure: RetrofitMeasureSummary }[];
    supply: "dh" | "hp";
}

const COST_COLOR: ColorValueHex = "#3E6FB6"
const ENERGY_COLOR: ColorValueHex = "#5F8FD2"

// chart variant -> measure field it shows
const VARIANT_FIELD = {
    Cost: 'costs_total',
    Energy: 'savings_energy_year',
} as const satisfies Record<ChartDataVariant, keyof RetrofitMeasureSummary>;


const RetrofitChartWrapper: React.FC<RetrofitSolutionChartProps> = ({
                                                                        currSolution,
                                                                        sortedMeasures,
                                                                        supply,
                                                                    }: RetrofitSolutionChartProps) => {

    const {t, tl, numberFormatHelper} = useTranslationContext();
    // Investitionskosten first, per Alex's feedback
    const [activeMetric, setActiveMetric] = useState<ChartDataVariant>("Cost");


    // convert to chart specific type
    const rows: ChartRow[] = useMemo(() => {
        // running total of the costs up to each measure, computed up front so the map below stays pure
        const cumulativeCosts: number[] = [];
        for (const {measure} of sortedMeasures) {
            cumulativeCosts.push((cumulativeCosts.at(-1) ?? 0) + measure[VARIANT_FIELD.Cost]);
        }

        return sortedMeasures.map(({key, measure}, idx) => {
            // left curve: cumulative costs, but remaining demand for energy
            const value: Record<ChartDataVariant, Record<ChartType, number>> = {
                Cost: {Normal: measure[VARIANT_FIELD.Cost], Cumulative: cumulativeCosts[idx]},
                Energy: {Normal: measure[VARIANT_FIELD.Energy], Cumulative: measure.Q_outg_year},
            };

            return {
                index: idx + 1,
                label: <ExplainerTerm term={`measureLabels.${key}` as TranslationPath}/>,
                value, // combined value, precomputed for easy access
                meta: {
                    amortization: supply === "dh" ? measure.amortization_dh : measure.amortization_hp,
                    demandEnergySqm: measure.Q_outg_year_per_sqm,
                },
            };
        });
    }, [sortedMeasures, supply, t]);

    const euro = (v: number) => `${numberFormatHelper(v, 0)} ${t(tl.units.euro)}`;
    const fixItems = [
        {label: t(tl.retroFitResult.cost_fixed_archi), value: currSolution.fix.archi},
        {label: t(tl.retroFitResult.cost_fixed_scaff), value: currSolution.fix.scaff},
        {label: t(tl.retroFitResult.cost_fixed_cons), value: currSolution.fix.cons},
    ].filter(item => item.value > 0);

    const pillStyle =(active: boolean, accent: ColorValueHex): React.CSSProperties => ({
        fontSize: 14,
        padding: "4px 10px",
        borderRadius: 999,
        border: `1.5px solid ${active ? accent : "var(--color-border-secondary)"}`,
        background: active ? accent : "rgba(255, 255, 255, 0.25)",
        color: active ? "#fff" : "var(--color-text-primary)",
        cursor: "pointer",
        fontWeight: 600,
        transition: "background 0.2s, transform 0.1s",
        backdropFilter: "blur(16px)",
        WebkitBackdropFilter: "blur(16px)",
    });


    return (
        // centered block on wide cards, see .retrofit-bar-chart
        <div className="retrofit-bar-chart" style={{fontFamily: "inherit", position: "relative"}}>


            {/* Toggles */}
            <div style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                flexWrap: "wrap",
                gap: 8,
                marginBottom: 16
            }}>
                <div style={{display: "flex", flexWrap: "wrap", gap: 6}}>
                    <button
                        onClick={() => setActiveMetric("Cost")}
                        style={pillStyle(activeMetric === "Cost", COST_COLOR)}
                    >
                        {t(tl.retroFitResult.chart_costs_title)}&nbsp;({t(tl.units.euro)})
                    </button>
                    <button
                        onClick={() => setActiveMetric("Energy")}
                        style={pillStyle(activeMetric === "Energy", ENERGY_COLOR)}
                    >
                        {t(tl.retroFitResult.chart_savings_title)}&nbsp;({t(tl.units.kwh_pa)})
                    </button>
                </div>
            </div>

            <SingleBarChart
                rows={rows}
                sparkStart={activeMetric === "Cost" ? 0 : currSolution.old.Q_outg_year}
                dataVariant={activeMetric}
            />

            {activeMetric === "Cost" && currSolution.fix.total > 0 && (
                <div style={{fontSize: 12, color: "var(--color-text-tertiary, #6b7280)", marginTop: 12}}>
                    {t(tl.retroFitResult.chart_fix_plus)} {euro(currSolution.fix.total)}:{" "}
                    {fixItems.map(item => `${item.label} ${euro(item.value)}`).join(" · ")}
                </div>
            )}
        </div>
    );
};

export default RetrofitChartWrapper;
