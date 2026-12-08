import React, {useLayoutEffect, useState} from "react";

/*
 * Shared layout of the retrofit bar charts (measure ranking, heat loss, heating costs).
 *
 * Narrow (phones): every row is stacked, name on top, the bar with its bold value, the grey detail below,
 * so the bars get the card's full width. Long names wrap instead of being cut off.
 * Wide (desktop): names sit right aligned in a column left of the bars, behind a divider line.
 * The name column has the same width in every chart, so the dividers line up from card to card.
 * The chart block itself is centered on wide cards (.retrofit-bar-chart), its text stays left aligned.
 */

export const NAME_HEIGHT = 20;      // name line above the bar (narrow)
export const BAR_ROW_HEIGHT = 28;   // bar line, holds the bar and its value
export const NOTE_HEIGHT = 18;      // grey detail line below the bar
export const ROW_GAP = 12;          // space between two rows

export const BAR_THICKNESS = 24;
export const VALUE_RESERVE = 84;    // room right of the longest bar for its bold value ("204.481 €")
export const MIN_BAR_SCALE = 40;    // the longest bar never gets shorter than this
export const MIN_TICK_SCALE = 140;  // shorter bar scales drop the grid lines, they'd only blur into a grey box

export const WIDE_CHART_MIN_WIDTH = 600;  // chart block width from which the names move left of the bars
export const NAME_COLUMN_WIDTH = 190;     // wide: name column incl. its padding, same in every chart
export const BAR_INSET = 10;              // space between the divider and the bars
export const DIVIDER = "1.5px solid var(--color-border-primary, rgba(0,0,0,0.15))";

/** Length of the longest bar for a bar column of the given width. */
export const barScaleFor = (columnWidth: number, reserve: number = VALUE_RESERVE) =>
    Math.max(MIN_BAR_SCALE, columnWidth - reserve);

// same colour as the bold values, so the name reads as the row's heading
export const nameStyle: React.CSSProperties = {
    minHeight: NAME_HEIGHT,
    display: "flex",
    alignItems: "center",
    gap: 6,
    fontSize: 14,
    lineHeight: 1.3,
    fontWeight: 500,
    color: "var(--color-text-primary, #1a1a1a)",
};

export const noteStyle: React.CSSProperties = {
    minHeight: NOTE_HEIGHT,
    display: "flex",
    alignItems: "center",
    fontSize: 12,
    color: "var(--color-text-tertiary, #6b7280)",
    whiteSpace: "nowrap",
};

export const valueStyle: React.CSSProperties = {
    position: "relative", // above the grid lines
    fontSize: 14,
    fontWeight: 600,
    color: "var(--color-text-primary, #1a1a1a)",
    marginLeft: 6,
    whiteSpace: "nowrap",
    flexShrink: 0,
};

/** Width of an element's content box, kept current with a ResizeObserver. */
export function useElementWidth(ref: React.RefObject<HTMLElement | null>, initial: number): number {
    const [width, setWidth] = useState(initial);
    useLayoutEffect(() => {
        const el = ref.current;
        if (!el) return;
        const cs = getComputedStyle(el); // content box, like the observer's contentRect
        setWidth(el.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight));
        const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
        observer.observe(el);
        return () => observer.disconnect();
    }, [ref]);
    return width;
}

/**
 * Layout of a chart block: wide or narrow, and the length of the longest bar.
 * `besideBars`: width other columns take beside the bars in both layouts (e.g. the ranking's curve).
 */
export function useBarChartLayout(ref: React.RefObject<HTMLElement | null>, besideBars = 0, reserve = VALUE_RESERVE) {
    const width = useElementWidth(ref, 560);
    const wide = width >= WIDE_CHART_MIN_WIDTH;
    const barColumn = width - besideBars - (wide ? NAME_COLUMN_WIDTH + BAR_INSET : 0);
    return {width, wide, barScale: barScaleFor(barColumn, reserve)};
}


/** Vertical grid lines behind a bar line, left out on short scales. */
export const BarTicks: React.FC<{ ticks: number[], max: number, scale: number }> = ({ticks, max, scale}) => (
    <>
        {scale >= MIN_TICK_SCALE && ticks.map((tick, i) => (
            <div key={i} style={{
                position: "absolute",
                top: 0,
                bottom: 0,
                left: (tick / max) * scale,
                borderLeft: "1px solid var(--color-border-tertiary, rgba(0,0,0,0.08))",
                pointerEvents: "none",
            }}/>
        ))}
    </>
);

export const BarLine = React.forwardRef<HTMLDivElement, { children: React.ReactNode }>(({children}, ref) => (
    <div ref={ref} style={{position: "relative", height: BAR_ROW_HEIGHT, display: "flex", alignItems: "center"}}>
        {children}
    </div>
));
BarLine.displayName = "BarLine";

/** Name cell of the wide layout: right aligned, beside the bar line, with the divider on its right. */
export const WideNameCell: React.FC<{ children: React.ReactNode, style?: React.CSSProperties }> = ({children, style}) => (
    <div style={{paddingRight: 10, borderRight: DIVIDER, ...style}}>
        <div style={{...nameStyle, minHeight: BAR_ROW_HEIGHT, justifyContent: "flex-end", textAlign: "right"}}>
            {children}
        </div>
    </div>
);


export interface BarChartRow {
    key: string;
    name: React.ReactNode;
    /** content of the bar line: ticks, bar and value */
    bar: React.ReactNode;
    /** grey detail below the bar */
    note?: React.ReactNode;
}

/** Rows of a plain bar chart (heat loss, heating costs) in the narrow or wide layout. */
export const BarChartRows: React.FC<{ rows: BarChartRow[], wide: boolean }> = ({rows, wide}) => {
    if (!wide) {
        return (
            <div style={{display: "flex", flexDirection: "column", gap: ROW_GAP}}>
                {rows.map((r) => (
                    <div key={r.key} style={{minWidth: 0}}>
                        <div style={nameStyle}>{r.name}</div>
                        <BarLine>{r.bar}</BarLine>
                        {r.note}
                    </div>
                ))}
            </div>
        );
    }

    // grid without row gap, the gap is padding, so the divider runs through
    return (
        <div style={{display: "grid", gridTemplateColumns: `${NAME_COLUMN_WIDTH}px minmax(0, 1fr)`}}>
            {rows.map((r, i) => {
                const paddingBottom = i < rows.length - 1 ? ROW_GAP : 0;
                return (
                    <React.Fragment key={r.key}>
                        <WideNameCell style={{gridColumn: 1, gridRow: i + 1, paddingBottom}}>{r.name}</WideNameCell>
                        <div style={{gridColumn: 2, gridRow: i + 1, paddingLeft: BAR_INSET, paddingBottom, minWidth: 0}}>
                            <BarLine>{r.bar}</BarLine>
                            {r.note}
                        </div>
                    </React.Fragment>
                );
            })}
        </div>
    );
};

/** Indent that puts an element (legend) under the bars instead of the names in the wide layout. */
export const barColumnIndent = (wide: boolean) => wide ? NAME_COLUMN_WIDTH + BAR_INSET : 0;
