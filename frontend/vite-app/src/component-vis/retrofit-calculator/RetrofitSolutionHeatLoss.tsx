import React, {useMemo, useRef} from "react";
import {BaseEnvelopeResponse, RetrofitTransmission,} from "../../api-handler/optimization-data-types.ts";

import {ColorValueHex} from "../helper/display-helper.ts";
import {useTranslationContext} from "../../translation-handler/translation-context.tsx";
import {TranslationPath} from "../../translation-handler/translations.ts";
import RetrofitCard from "./RetrofitCard.tsx";
import {ExplainerInfoText} from "../../component-ui/ui-helper/info-icon/ExplainerInfo.tsx";
import {
    BarChartRows,
    barColumnIndent,
    noteStyle,
    useBarChartLayout,
    valueStyle,
} from "./chart/bar-chart-layout.tsx";

interface RetrofitSolutionHeatLossProps {
    transmission: RetrofitTransmission;}

// same blue as the measure chart's cost pill
const LOSS_COLOR: ColorValueHex = "#3E6FB6";
const LOSS_HATCH_OLD = `repeating-linear-gradient(45deg, ${LOSS_COLOR}40 0 4px, transparent 4px 8px)`;

const TB_KEY = "thermal_bridges";
const LOSS_BAR_THICKNESS = 16;

interface LossRow {
    key: string;
    lossOld: number;  // W/K
    lossNew: number;  // W/K
}

// Transmission loss per element plus thermal bridges, largest today first.
const buildLossRows = (tr: RetrofitTransmission): LossRow[] => {
    const rows: LossRow[] = (Object.keys(tr.old.envl) as (keyof BaseEnvelopeResponse)[])
        .flatMap((key) => {
            const oldEl = tr.old.envl[key];
            const newEl = tr.new.envl[key];
            if (!oldEl || !newEl) return [];
            return [{key, lossOld: oldEl.H_T, lossNew: newEl.H_T}];
        });
    rows.push({key: TB_KEY, lossOld: tr.old.H_T_TB, lossNew: tr.new.H_T_TB});
    return rows.filter((r) => r.lossOld > 0).sort((a, b) => b.lossOld - a.lossOld);
};


// Shows heat loss per envelope element, today vs. after retrofit.
const RetrofitSolutionHeatLoss: React.FC<RetrofitSolutionHeatLossProps> = ({
                                                                               transmission,
                                                                           }: RetrofitSolutionHeatLossProps) => {

    const {t, tl, numberFormatHelper} = useTranslationContext();
    const rf = tl.retroFitResult;

    const rows = useMemo(() => buildLossRows(transmission), [transmission]);
    // bar length follows the chart width
    const chartRef = useRef<HTMLDivElement>(null);
    const {wide, barScale} = useBarChartLayout(chartRef);
    if (rows.length === 0) return null;
    const maxLoss = rows[0].lossOld;

    // both bars share the scale: the hatched one is today, the solid one after retrofit lies on top of it
    const barStyle = (loss: number, color: string): React.CSSProperties => ({
        position: "absolute",
        top: 0,
        bottom: 0,
        left: 0,
        width: loss / maxLoss * barScale,
        background: color,
        borderRadius: "0 4px 4px 0",
    });

    const swatch = (color: string) => (
        <span style={{width: 10, height: 10, borderRadius: 2, background: color, display: "inline-block"}}/>
    );

    return (
        <RetrofitCard
            title={t(rf.heat_loss_title)}
            subtitle={<>
                <ExplainerInfoText info="transmission_heat_loss" display="underline">
                    {t(rf.heat_loss_sub_term)}
                </ExplainerInfoText>{" "}
                {t(rf.heat_loss_sub)}
            </>}
        >
            {/* phones: name above the bar; wide cards: names left of the bars (see bar-chart-layout) */}
            <div ref={chartRef} className="retrofit-bar-chart">
                <BarChartRows wide={wide} rows={rows.map((r) => {
                    // TODO: move reduction share to the opt container
                    const reductionPct = (1 - r.lossNew / r.lossOld) * 100;
                    const changed = Math.round(reductionPct) !== 0;
                    return {
                        key: r.key,
                        name: r.key === TB_KEY
                            ? t(rf.thermal_bridges)
                            : t(`measureLabels.${r.key}` as TranslationPath),
                        bar: <>
                            <div style={{
                                width: r.lossOld / maxLoss * barScale,
                                flexShrink: 0,
                                height: LOSS_BAR_THICKNESS,
                                position: "relative",
                            }}>
                                <div style={barStyle(r.lossOld, LOSS_HATCH_OLD)}/>
                                <div style={barStyle(r.lossNew, LOSS_COLOR)}/>
                            </div>
                            <span style={changed ? valueStyle : {
                                ...valueStyle,
                                fontWeight: 400,
                                color: "var(--color-text-tertiary, #6b7280)",
                            }}>
                                {changed
                                    ? `−${numberFormatHelper(reductionPct, 0)} ${t(tl.units.percent)}`
                                    : t(rf.heat_loss_unchanged)}
                            </span>
                        </>,
                        note: <div style={noteStyle}>
                            {numberFormatHelper(r.lossOld, 0)} → {numberFormatHelper(r.lossNew, 0)} {t(tl.units.w_k)}
                        </div>,
                    };
                })}/>

                <div style={{
                    display: "flex", alignItems: "center", gap: 6, marginTop: 12, fontSize: 12,
                    marginLeft: barColumnIndent(wide), color: "var(--color-text-tertiary, #6b7280)",
                }}>
                    {swatch(LOSS_HATCH_OLD)}<span>{t(rf.old)}</span>
                    <span style={{marginLeft: 8, display: "inline-flex"}}>{swatch(LOSS_COLOR)}</span>
                    <span>{t(rf.new)}</span>
                </div>
            </div>
        </RetrofitCard>
    );
};

export default RetrofitSolutionHeatLoss;
