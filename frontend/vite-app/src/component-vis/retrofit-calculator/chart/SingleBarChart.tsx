import React from "react";


export type ChartType = 'Normal' | 'Cumulative';
export type ChartDataVariant = 'Cost' | 'Energy';

export interface ChartRow {
    index: number;
    label: string;
    value: Record<ChartDataVariant, Record<ChartType, number>>;
    meta: {
        amortization: number;
        effectiveSavingsEnergyPerEuro: number | null;
        savingsCostEnergy: number;
        demandEnergySqm: number;
        savingsEnergyPercent: number;
    };
}

export interface TooltipContent {
    visible: boolean;
    x: number;
    y: number;
    row: ChartRow | null;
}

const BAR_WIDTH = 50;
const CHART_HEIGHT = 180;
const GAP = 8;
const TICK_COUNT = 4;

const gridLineStyle = {
    position: "absolute" as const,
    left: 0,
    right: 0,
    borderTop: "1px dashed var(--color-border-tertiary)",
    pointerEvents: "none" as const,
};




interface RetrofitSolutionChartProps {
    containerRef: React.RefObject<HTMLDivElement | null>,
    rows: ChartRow[];
    chartType: ChartType;
    dataVariant: ChartDataVariant;
    setTooltip: React.Dispatch<React.SetStateAction<TooltipContent>>
    y_axis_width: number,
    color: string,
    growDown: boolean,
}


const SingleBarChart: React.FC<RetrofitSolutionChartProps> = ({
    containerRef,
    rows,
    chartType,
    dataVariant,
    setTooltip,
    y_axis_width,
    color,
    growDown,
}: RetrofitSolutionChartProps) => {


    const getMax = (rows: ChartRow[], variant: ChartDataVariant, type: ChartType) =>
        Math.max(...rows.map((r) => r.value[variant][type]), 1);

    const formatCost = (v: number) =>
        v >= 1000 ? `€${(v / 1000).toFixed(0)}k` : `€${v.toFixed(0)}`;
    const formatSavings = (v: number) =>
        v >= 1000 ? `${(v / 1000).toFixed(0)}k` : `${v.toFixed(0)}`;


    const max = getMax(rows, dataVariant, chartType)

    const ticks = Array.from({ length: TICK_COUNT + 1 }, (_, i) => {
        return (max / TICK_COUNT) * i
    });

    const handleMouseMove = (e: React.MouseEvent, row: ChartRow) => {
        const rect = containerRef.current?.getBoundingClientRect();
        if (!rect) return;
        setTooltip({ visible: true, x: e.clientX - rect.left, y: e.clientY - rect.top, row });
    };
    const handleMouseLeave = () =>
        setTooltip((prev) => ({ ...prev, visible: false }));


    return (
        <div style={{ display: "flex", alignItems: "center" }}>
            {/* Y-axis */}
            <div style={{
                width: y_axis_width,
                flexShrink: 0,
                position: "relative",
                height: CHART_HEIGHT
                }}
            >
                {ticks.slice(1).map((tick, i) => {
                    const pct = tick / max;
                    const top = growDown
                        ? pct * CHART_HEIGHT
                        : (1 - pct) * CHART_HEIGHT;
                    return (
                        <div key={i} style={{
                            position: "absolute",
                            right: 6,
                            top,
                            transform: "translateY(-50%)",
                            fontSize: 12,
                            color: "var(--color-text-tertiary)",
                            whiteSpace: "nowrap",
                        }}>
                            {dataVariant == "Cost" ? formatCost(tick) : formatSavings(tick)}
                        </div>
                    );
                })}
                {/* Y-axis line */}
                <div style={{
                    position: "absolute",
                    right: 0,
                    top: 0,
                    bottom: 0,
                    borderRight: "1.5px solid var(--color-border-primary)",
                    }}
                />
            </div>

            {/* Bars + grid */}
            <div style={{flex: 1,}}>
                <div style={{
                    position: "relative",
                    height: CHART_HEIGHT,
                    display: "flex",
                    alignItems: growDown ? "flex-start" : "flex-end",
                    gap: GAP,
                    paddingLeft: GAP,
                }}>
                    {/* Grid lines */}
                    {ticks.slice(1).map((tick, i) => {
                        const pct = tick / max;
                        const top = growDown
                            ? pct * CHART_HEIGHT
                            : (1 - pct) * CHART_HEIGHT;
                        return (
                            <div key={i} style={{ ...gridLineStyle, top }} />
                        );
                    })}

                    {/* Bars */}
                    {rows.map((row, i) => {
                        const val = row.value[dataVariant][chartType]
                        const barH = (val / max) * (CHART_HEIGHT - 20);

                        return (
                            <div key={i}
                                 onMouseMove={(e) => handleMouseMove(e, row)}
                                 onMouseLeave={handleMouseLeave}
                                 style={{
                                     position: "relative",
                                     display: "flex",
                                     flexDirection: "row",       // changed to row to place bars side by side
                                     alignItems: growDown ? "flex-start" : "flex-end",
                                     flexShrink: 0,
                                     gap: 3,
                                 }}
                            >
                                {/* index number */}
                                {!growDown && (
                                    <div style={{
                                        position: "absolute",
                                        top: -18,
                                        left: 0,
                                        right: 0,
                                        textAlign: "center",
                                        fontSize: 12,
                                        fontWeight: 500,
                                        color: "var(--color-text-secondary)",
                                    }}>
                                        {row.index}
                                    </div>
                                )}

                                {/* Main bar */}
                                <div style={{
                                    width: BAR_WIDTH,
                                    height: barH,
                                    background: color,
                                    borderRadius: growDown ? "0 0 4px 4px" : "4px 4px 0 0",
                                    cursor: "pointer",
                                    display: "flex",
                                    alignItems: growDown ? "flex-start" : "flex-end",
                                    justifyContent: "center",
                                    paddingBottom: growDown ? 0 : 4,
                                    paddingTop: growDown ? 4 : 0,
                                    boxSizing: "border-box",
                                    minHeight: 20,
                                }}>
                                <span style={{ fontSize: 10, fontWeight: 500, color: "#fff", whiteSpace: "nowrap" }}>
                                    {dataVariant == "Cost" ? formatCost(val) : formatSavings(val)}
                                </span>
                                </div>
                            </div>
                        );
                    })}
                </div>
            </div>
        </div>
    );
}

export default SingleBarChart;