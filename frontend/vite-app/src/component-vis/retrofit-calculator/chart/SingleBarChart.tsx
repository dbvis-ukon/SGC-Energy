import React, {useLayoutEffect, useRef, useState} from "react";
import {getEnergyDemandColor, getEnergyTextColor} from "../../helper/display-helper.ts";
import {useTranslationContext} from "../../../translation-handler/translation-context.tsx";
import {ExplainerInfoText} from "../../../component-ui/ui-helper/info-icon/ExplainerInfo.tsx";
import {ExplainerTerm} from "../../../component-ui/ui-helper/info-icon/ExplainerTerm.tsx";
import {
    BAR_INSET,
    BAR_THICKNESS,
    BarLine,
    barScaleFor,
    BarTicks,
    NAME_COLUMN_WIDTH,
    nameStyle,
    noteStyle,
    ROW_GAP,
    useBarChartLayout,
    valueStyle,
    WideNameCell,
} from "./bar-chart-layout.tsx";


export type ChartType = 'Normal' | 'Cumulative';
export type ChartDataVariant = 'Cost' | 'Energy';

export interface ChartRow {
    index: number;
    label: React.ReactNode;
    value: Record<ChartDataVariant, Record<ChartType, number>>;
    meta: {
        amortization: number | null;
        demandEnergySqm: number;
    };
}

const TICK_COUNT = 4;
const SPARK_TOP_PAD = 16;       // headroom above row 1 for the 0% anchor + label
const VALUE_RESERVE = 76;       // room right of the longest bar for "204.481 €"
const INLINE_LABEL_MIN_WIDTH = 110; // below this the value label moves outside the bar

// curve column beside the bars; narrow cards (phones) get a tighter one, so the bars keep some length
interface SparkLayout {
    labelGutter: number;        // reserved space for the cumulative value labels
    curveWidth: number;         // horizontal span the curve itself wiggles across
    connector: number;          // runway from the 0% baseline to the divider, spanned by the dot→bar connectors
    fontSize: number;
}
const SPARK_REGULAR: SparkLayout = {labelGutter: 56, curveWidth: 40, connector: 16, fontSize: 12};
const SPARK_COMPACT: SparkLayout = {labelGutter: 44, curveWidth: 26, connector: 10, fontSize: 11};
const COMPACT_CHART_WIDTH = 420;
const sparkWidthOf = (s: SparkLayout) => s.labelGutter + s.curveWidth + s.connector;

const GRAD_ID = "retrofit-spark-grad";

// each bar (and the sparkline that tracks it) is tinted by the energy class the
// building lands in after that measure — same scale, same colours
const rowColor = (row: ChartRow): string => getEnergyDemandColor(row.meta.demandEnergySqm);

/** y of every bar center and the height of the rows, measured, since wrapped names make rows taller */
interface RowGeometry {
    centers: number[];
    height: number;
}

const sameGeometry = (a: RowGeometry, b: RowGeometry) =>
    a.height === b.height && a.centers.length === b.centers.length && a.centers.every((c, i) => c === b.centers[i]);


interface SingleBarChartProps {
    rows: ChartRow[];
    sparkStart: number;
    dataVariant: ChartDataVariant;
}


// Measure ranking: cumulative curve left of the bars. Phones: name above each bar.
// Wide cards: names right aligned in a column left of the curve, like the other charts.
const SingleBarChart: React.FC<SingleBarChartProps> = ({
    rows,
    sparkStart,
    dataVariant,
}: SingleBarChartProps) => {

    const {t, tl, numberFormatHelper} = useTranslationContext();
    const formatSpecific = (v: number) => `${numberFormatHelper(v, 0)} ${t(tl.units.kwh_pa_sqm)}`;
    const formatYears = (v: number | null) => v == null ? "–" : `${numberFormatHelper(v, 1)} ${t(tl.units.years)}`;
    const unit = t(dataVariant === "Cost" ? tl.units.euro : tl.units.kwh_pa);
    const format = (v: number) => `${numberFormatHelper(v, 0)} ${unit}`;

    // narrow cards get the compact curve column, the bars get what is left beside it
    const chartRef = useRef<HTMLDivElement>(null);
    const {width, wide} = useBarChartLayout(chartRef);
    const spark = width < COMPACT_CHART_WIDTH ? SPARK_COMPACT : SPARK_REGULAR;
    const sparkWidth = sparkWidthOf(spark);
    const barScale = barScaleFor(width - sparkWidth - BAR_INSET - (wide ? NAME_COLUMN_WIDTH : 0), VALUE_RESERVE);

    const singleOf = (r: ChartRow) => r.value[dataVariant]["Normal"];
    const cumulativeOf = (r: ChartRow) => r.value[dataVariant]["Cumulative"];

    // bars and sparkline use separate scales: largest single measure vs. grand total
    const barMax = Math.max(...rows.map(singleOf), 1);
    const cumMax = Math.max(sparkStart, ...rows.map(cumulativeOf), 1);
    const ticks = Array.from({length: TICK_COUNT}, (_, i) => (barMax / TICK_COUNT) * (i + 1));

    // measure where the bars ended up, the curve's points follow them
    const sparkCellRef = useRef<HTMLDivElement>(null);
    const barLineRefs = useRef<(HTMLDivElement | null)[]>([]);
    const [geometry, setGeometry] = useState<RowGeometry>({centers: [], height: 0});
    useLayoutEffect(() => {
        const cell = sparkCellRef.current;
        if (!cell) return;
        const cellRect = cell.getBoundingClientRect();
        const next: RowGeometry = {
            centers: rows.map((_, i) => {
                const r = barLineRefs.current[i]?.getBoundingClientRect();
                return r ? Math.round(r.top - cellRect.top + r.height / 2) : 0;
            }),
            height: Math.round(cellRect.height),
        };
        setGeometry(prev => sameGeometry(prev, next) ? prev : next);
    });
    const trackHeight = geometry.height;
    const measured = geometry.centers.length === rows.length && trackHeight > 0;

    const pctToX = (pct: number) => spark.labelGutter + (1 - pct) * (spark.curveWidth - 6) + 3;
    const baselineX = pctToX(0); // the zero line, nearest the bars

    type SparkPoint = { x: number; y: number; value: number; row: ChartRow; color: string };
    const sparkPoints: SparkPoint[] = measured ? rows.map((row, i) => {
        const value = cumulativeOf(row);
        return {x: pctToX(value / cumMax), y: geometry.centers[i], value, row, color: rowColor(row)};
    }) : [];
    const lastSpark = sparkPoints[sparkPoints.length - 1];

    // virtual anchor before the first measure: 0 for costs, existing demand for energy
    const startPoint = {x: pctToX(sparkStart / cumMax), y: 0};
    const linePoints = [startPoint, ...sparkPoints].map((p) => `${p.x},${p.y}`).join(" ");
    // area is capped FLAT at the last point (straight across to the baseline) instead of
    // running diagonally back to the bottom corner
    const areaPoints = lastSpark
        ? [`${baselineX},0`, ...[startPoint, ...sparkPoints].map((p) => `${p.x},${p.y}`), `${baselineX},${lastSpark.y}`].join(" ")
        : "";

    // gradient steps through each row's bar colour; userSpaceOnUse so <polygon> and <polyline> stay aligned
    const gradStops = lastSpark
        ? [
            {offset: 0, color: sparkPoints[0].color},
            ...sparkPoints.map((p) => ({
                offset: Math.min(1, Math.max(0, trackHeight > 0 ? p.y / trackHeight : 0)),
                color: p.color,
            })),
            {offset: 1, color: lastSpark.color},
        ]
        : [];

    const headerStyle: React.CSSProperties = {
        fontSize: 12,
        fontWeight: 600,
        color: "var(--color-text-secondary, #555)",
        paddingBottom: 6 + SPARK_TOP_PAD,
    };

    // columns: [names (wide)] [curve] [bars]
    const sparkCol = wide ? 2 : 1;
    const barCol = wide ? 3 : 2;

    return (
        <div ref={chartRef} style={{
            display: "grid",
            gridTemplateColumns: `${wide ? `${NAME_COLUMN_WIDTH}px ` : ""}${sparkWidth}px minmax(0, 1fr)`,
            alignItems: "end",
        }}>
            {/* header row */}
            <div style={{...headerStyle, gridColumn: sparkCol, gridRow: 1, textAlign: "right", paddingRight: 6}}>
                {t(dataVariant === "Cost" ? tl.retroFitResult.chart_header_cumulative : tl.retroFitResult.chart_header_demand)} ({unit})
            </div>
            <div style={{...headerStyle, gridColumn: barCol, gridRow: 1, paddingLeft: BAR_INSET, minWidth: 0}}>
                {t(dataVariant === "Cost" ? tl.retroFitResult.chart_header_single : tl.retroFitResult.chart_header_savings)}
                <span style={{fontWeight: 400, color: "var(--color-text-tertiary, #6b7280)"}}>
                    {" · "}
                    {dataVariant === "Cost"
                        ? <ExplainerInfoText info="amortization" display="underline">
                            {t(tl.retroFitResult.amortization)}
                        </ExplainerInfoText>
                        : <ExplainerTerm term={tl.retroFitResult.specific_demand_short}/>}
                </span>
            </div>

            {/* Cumulative trend + dot→bar connectors + the black divider, spanning all rows; its right edge
                is exactly where the bars begin */}
            <div ref={sparkCellRef} style={{gridColumn: sparkCol, gridRow: `2 / span ${rows.length}`, alignSelf: "stretch", position: "relative"}}>
                {measured && (
                    <svg width={sparkWidth} height={trackHeight} style={{position: "absolute", top: 0, left: 0, overflow: "visible"}}>
                        <defs>
                            <linearGradient id={GRAD_ID} gradientUnits="userSpaceOnUse" x1={0} y1={0} x2={0} y2={trackHeight}>
                                {gradStops.map((s, i) => (
                                    <stop key={i} offset={s.offset} stopColor={s.color}/>
                                ))}
                            </linearGradient>
                        </defs>

                        <polygon points={areaPoints} fill={`url(#${GRAD_ID})`} fillOpacity={0.16}/>

                        {/* horizontal connector: every dot links straight across the area to the start of its bar */}
                        {sparkPoints.map((p, i) => (
                            <line key={i} x1={p.x} y1={p.y} x2={sparkWidth} y2={p.y}
                                  stroke={p.color} strokeWidth={1.5} strokeOpacity={0.5}/>
                        ))}

                        <polyline
                            points={linePoints}
                            fill="none"
                            stroke={`url(#${GRAD_ID})`}
                            strokeWidth={2.5}
                            strokeLinejoin="round"
                            strokeLinecap="round"
                        />

                        <circle cx={startPoint.x} cy={startPoint.y} r={3} fill="var(--color-text-secondary, #6b7280)" stroke="var(--color-bg-primary, #fff)" strokeWidth={2}/>
                        <text x={startPoint.x - 6} y={startPoint.y + 3} fontSize={spark.fontSize} textAnchor="end" fill="var(--color-text-tertiary, #6b7280)">
                            {numberFormatHelper(sparkStart, 0)}
                        </text>

                        {sparkPoints.map((p, i) => (
                            <g key={i}>
                                <circle cx={p.x} cy={p.y} r={3} fill={p.color} stroke="var(--color-bg-primary, #fff)" strokeWidth={2} pointerEvents="none"/>
                                <text x={p.x - 6} y={p.y + 3} fontSize={spark.fontSize} textAnchor="end" fill="var(--color-text-tertiary, #6b7280)">
                                    {numberFormatHelper(p.value, 0)}
                                </text>
                            </g>
                        ))}

                        {/* black divider between the curve and the bars */}
                        <line x1={sparkWidth} y1={-SPARK_TOP_PAD} x2={sparkWidth} y2={trackHeight + 2}
                              stroke="var(--color-text-primary, #111111)" strokeWidth={2}/>
                    </svg>
                )}
            </div>

            {rows.map((row, i) => {
                const color = rowColor(row);
                const displayVal = singleOf(row);
                const barW = Math.max((displayVal / barMax) * barScale, 4);
                const labelInline = barW >= INLINE_LABEL_MIN_WIDTH;
                const fg = getEnergyTextColor(color);
                // the gap is padding, so the name column's divider runs through
                const paddingBottom = i < rows.length - 1 ? ROW_GAP : 0;

                const secondary = dataVariant === "Cost"
                    ? formatYears(row.meta.amortization)
                    : formatSpecific(row.meta.demandEnergySqm);

                const name = <>
                    <span style={{flexShrink: 0, fontWeight: 600}}>{row.index}.</span>
                    <span>{row.label}</span>
                </>;

                return (
                    <React.Fragment key={row.index}>
                        {wide && (
                            <WideNameCell style={{gridColumn: 1, gridRow: i + 2, paddingBottom, alignSelf: "stretch"}}>
                                {name}
                            </WideNameCell>
                        )}
                        <div style={{gridColumn: barCol, gridRow: i + 2, paddingLeft: BAR_INSET, paddingBottom, minWidth: 0, alignSelf: "stretch"}}>
                            {!wide && <div style={nameStyle}>{name}</div>}

                            <BarLine ref={(el) => {
                                barLineRefs.current[i] = el;
                            }}>
                                <BarTicks ticks={ticks} max={barMax} scale={barScale}/>
                                <div style={{
                                    position: "relative",
                                    display: "flex",
                                    alignItems: "center",
                                    width: barW,
                                    height: BAR_THICKNESS,
                                    flexShrink: 0,
                                    borderRadius: "0 4px 4px 0",
                                    overflow: "hidden",
                                    background: color,
                                    paddingLeft: 6,
                                    boxSizing: "border-box",
                                }}>
                                    {labelInline && (
                                        <span style={{fontSize: 14, fontWeight: 600, color: fg, whiteSpace: "nowrap"}}>
                                            {format(displayVal)}
                                        </span>
                                    )}
                                </div>
                                {!labelInline && <span style={valueStyle}>{format(displayVal)}</span>}
                            </BarLine>

                            <div style={noteStyle}>{secondary}</div>
                        </div>
                    </React.Fragment>
                );
            })}
        </div>
    );
}

export default SingleBarChart;
