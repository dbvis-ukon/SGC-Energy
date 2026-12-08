import {CleanRetrofitOutput, HeatSupplyAnnualCosts} from "../../api-handler/optimization-data-types.ts";
import React, {useEffect, useRef, useState} from "react";

import {ColorValueHex} from "../helper/display-helper.ts";
import {useTranslationContext} from "../../translation-handler/translation-context.tsx";
import {
    BAR_THICKNESS,
    BarChartRows,
    barColumnIndent,
    BarTicks,
    noteStyle,
    useBarChartLayout,
    valueStyle,
} from "./chart/bar-chart-layout.tsx";
import {ExplainerInfoIcon, ExplainerInfoText} from "../../component-ui/ui-helper/info-icon/ExplainerInfo.tsx";
import RetrofitTooltip from "./RetrofitTooltip.tsx";

interface RetrofitSolutionHeatingProps {
    currSolution: CleanRetrofitOutput
}

type Supply = "hp" | "dh";
type Segment = "capital" | "om" | "energy";

interface SelectedSegment {
    supply: Supply;
    segment: Segment;
    x: number;
    y: number;
}

const SEGMENTS: Segment[] = ["capital", "om", "energy"];

const SEGMENT_COLOR: Record<Segment, ColorValueHex> = {
    capital: "#3E6FB6",
    om: "#5F8FD2",
    energy: "#A9C4EA",
};

const TICK_COUNT = 4;
const SEGMENT_GAP = 2;


// Shows net annual heat supply costs after retrofit as stacked bars per supply option.
const RetrofitSolutionHeating: React.FC<RetrofitSolutionHeatingProps> = (
    {
        currSolution,
    }: RetrofitSolutionHeatingProps
) => {

    const {t, tl, numberFormatHelper} = useTranslationContext();
    const rf = tl.retroFitResult;

    const containerRef = useRef<HTMLDivElement>(null);
    const [selected, setSelected] = useState<SelectedSegment | null>(null);
    const [hovered, setHovered] = useState<SelectedSegment | null>(null);
    const shown = hovered ?? selected;

    useEffect(() => {
        if (!selected) return;
        const close = (e: MouseEvent) => {
            if (!containerRef.current?.contains(e.target as Node)) setSelected(null);
        };
        document.addEventListener("click", close);
        return () => document.removeEventListener("click", close);
    }, [selected]);

    const costs: Record<Supply, HeatSupplyAnnualCosts> = currSolution.annual_costs_new;
    const euro = (v: number) => `${numberFormatHelper(v, 0)} ${t(tl.units.euro)}`;
    const euroYear = (v: number) => `${numberFormatHelper(v, 0)} ${t(tl.units.euro_year_short)}`;

    const segmentLabel: Record<Segment, string> = {
        capital: t(rf.cost_capital),
        om: t(rf.cost_om),
        energy: t(rf.cost_energy),
    };

    const supplies: { key: Supply, label: string, investment: string[] }[] = [
        {
            key: "hp",
            label: t(rf.heating_hp),
            investment: [`${t(rf.cost_install)} ${euro(currSolution.new.hp_install_phi_costs)}`],
        },
        {
            key: "dh",
            label: t(rf.heating_dh),
            investment: [
                `${t(rf.cost_install)} ${euro(currSolution.new.dh_install_phi_costs)}`,
                `${t(rf.cost_connect)} ${euro(currSolution.install_costs.dh_connect ?? 0)}`,
            ],
        },
    ];

    // bar length and layout (names above or beside the bars) follow the chart width
    const {wide, barScale: chartWidth} = useBarChartLayout(containerRef);

    const scaleMax = Math.max(costs.hp.total, costs.dh.total, 1);
    const ticks = Array.from({length: TICK_COUNT}, (_, i) => (scaleMax / TICK_COUNT) * (i + 1));

    // Toggles the tooltip of the clicked segment; clicks elsewhere close it.
    const handleClick = (e: React.MouseEvent) => {
        const el = (e.target as Element).closest<HTMLElement>("[data-segment]");
        const supply = el?.dataset.supply as Supply | undefined;
        const segment = el?.dataset.segment as Segment | undefined;
        const rect = containerRef.current?.getBoundingClientRect();
        if (!supply || !segment || !rect || (selected?.supply === supply && selected.segment === segment)) {
            setSelected(null);
            return;
        }
        setSelected({supply, segment, x: e.clientX - rect.left, y: e.clientY - rect.top});
    };

    // Shows the tooltip while hovering with a mouse (desktop only).
    // One handler on the chart (like the click), it finds the segment under the pointer.
    const handlePointerMove = (e: React.PointerEvent) => {
        if (e.pointerType !== "mouse") return;
        const el = (e.target as Element).closest<HTMLElement>("[data-segment]");
        const supply = el?.dataset.supply as Supply | undefined;
        const segment = el?.dataset.segment as Segment | undefined;
        const rect = containerRef.current?.getBoundingClientRect();
        if (!supply || !segment || !rect) {
            setHovered(null);
            return;
        }
        setHovered({supply, segment, x: e.clientX - rect.left, y: e.clientY - rect.top});
    };

    return (
        // centered block on wide cards, see .retrofit-bar-chart
        <div ref={containerRef} onClick={handleClick} onPointerMove={handlePointerMove}
             onPointerLeave={() => setHovered(null)} className="retrofit-bar-chart" style={{position: "relative"}}>

            <div style={{fontSize: 13, marginBottom: 16}}>
                <span style={{color: "#888"}}>{t(rf.heating_load_new)}</span>
                {" "}
                <strong>{numberFormatHelper(currSolution.new.Phi_h_max / 1000, 1)} {t(tl.units.kwatt)}</strong>
                {" "}
                <ExplainerInfoIcon info="heating_load_method" variant="warning"/>
            </div>

            <div style={{fontSize: 12, fontWeight: 600, color: "var(--color-text-secondary, #555)", marginBottom: 6, marginLeft: barColumnIndent(wide)}}>
                <ExplainerInfoText info="annual_costs" display="underline">{t(rf.annual_costs)}</ExplainerInfoText>
                {" "}({t(tl.units.euro_year_short)})
            </div>

            {/* phones: name above the bar; wide cards: names left of the bars (see bar-chart-layout) */}
            <BarChartRows wide={wide} rows={supplies.map((s) => {
                const c = costs[s.key];
                return {
                    key: s.key,
                    name: s.label,
                    bar: <>
                        <BarTicks ticks={ticks} max={scaleMax} scale={chartWidth}/>
                        <div style={{
                            position: "relative",
                            display: "flex",
                            gap: SEGMENT_GAP,
                            height: BAR_THICKNESS,
                            flexShrink: 0,
                            borderRadius: "0 4px 4px 0",
                            overflow: "hidden",
                        }}>
                            {SEGMENTS.filter((seg) => c[seg] > 0).map((seg) => {
                                const dimmed = shown?.supply === s.key && shown.segment !== seg;
                                return (
                                    <div key={seg}
                                         data-supply={s.key}
                                         data-segment={seg}
                                         style={{
                                             width: Math.max((c[seg] / scaleMax) * chartWidth, 2),
                                             height: "100%",
                                             flexShrink: 0,
                                             background: SEGMENT_COLOR[seg],
                                             opacity: dimmed ? 0.45 : 1,
                                             transition: "opacity 0.15s",
                                             cursor: "pointer",
                                         }}/>
                                );
                            })}
                        </div>
                        <span style={valueStyle}>{euroYear(c.total)}</span>
                    </>,
                    // one-off costs; each part stays whole, on phones the line wraps between them
                    note: <div style={{...noteStyle, flexWrap: "wrap", whiteSpace: "normal"}}>
                        {s.investment.map((part, j) => (
                            <span key={j} style={{whiteSpace: "nowrap"}}>
                                {j > 0 && <>&nbsp;·&nbsp;</>}{part}
                            </span>
                        ))}
                    </div>,
                };
            })}/>

            <div style={{display: "flex", alignItems: "center", flexWrap: "wrap", gap: 14, marginTop: 12, fontSize: 12, marginLeft: barColumnIndent(wide)}}>
                {SEGMENTS.map((seg) => (
                    <span key={seg} style={{display: "inline-flex", alignItems: "center", gap: 6, color: "var(--color-text-secondary, #555)"}}>
                        <span style={{width: 10, height: 10, borderRadius: 2, background: SEGMENT_COLOR[seg]}}/>
                        {segmentLabel[seg]}
                    </span>
                ))}
            </div>
            {shown && (
                <RetrofitTooltip anchor={{x: shown.x, y: shown.y}} content={{
                    title: t(shown.supply === "hp" ? rf.heating_hp : rf.heating_dh),
                    rows: [{label: segmentLabel[shown.segment], value: euroYear(costs[shown.supply][shown.segment])}],
                }}/>
            )}
        </div>
    )
}

export default RetrofitSolutionHeating;
