import React, {useLayoutEffect, useRef} from "react";

/** Pointer position relative to the positioned parent. */
export interface TooltipAnchor {
    x: number;
    y: number;
}

export interface TooltipRow {
    label: string;
    value?: string;
}

export interface TooltipContent {
    title?: string;
    rows: TooltipRow[];
}

const TOOLTIP_MAX_W = 220;
const ANCHOR_GAP = 12;          // px between pointer and tooltip
// parents narrower than this get the smaller font, so the tooltip doesn't cover half the chart
const COMPACT_PARENT_WIDTH = 360;

interface RetrofitTooltipProps {
    anchor: TooltipAnchor;
    content: TooltipContent;
}

// Glass tooltip for chart elements: bold title, then one label/value line per row.
// Always centered above the pointer (there is room above every chart), shifted sideways to stay within the parent.
const RetrofitTooltip: React.FC<RetrofitTooltipProps> = ({anchor, content}) => {
    const ref = useRef<HTMLDivElement>(null);

    // place after measuring, before paint (written to the style directly, no second render)
    useLayoutEffect(() => {
        const el = ref.current;
        const parent = el?.offsetParent as HTMLElement | null;
        if (!el || !parent) return;
        const parentWidth = parent.clientWidth;
        el.style.maxWidth = `${Math.min(TOOLTIP_MAX_W, parentWidth)}px`;
        el.style.fontSize = parentWidth < COMPACT_PARENT_WIDTH ? "11px" : "12px";
        const w = el.offsetWidth;
        const x = Math.min(Math.max(anchor.x - w / 2, 0), Math.max(parentWidth - w, 0));
        el.style.left = `${x}px`;
        el.style.top = `${anchor.y - ANCHOR_GAP - el.offsetHeight}px`;
        el.style.visibility = "visible";
    });

    return (
        <div ref={ref} style={{
            position: "absolute",
            top: 0,
            left: 0,
            visibility: "hidden", // until placed
            width: "max-content",
            maxWidth: TOOLTIP_MAX_W,
            background: "rgba(255, 255, 255, 0.4)",
            border: "0.5px solid var(--color-border-secondary)",
            borderRadius: "8px",
            padding: "6px 10px",
            fontSize: 12,
            lineHeight: 1.5,
            pointerEvents: "none",
            zIndex: 2000,
            color: "var(--color-text-primary)",
            boxShadow: "0 4px 12px rgba(0,0,0,0.15)",
            backdropFilter: "blur(12px)",
            WebkitBackdropFilter: "blur(12px)",
        }}>
            {content.title && <div style={{fontWeight: 600}}>{content.title}</div>}
            {content.rows.map((row, i) => (
                <div key={i} style={{color: "var(--color-text-secondary)"}}>
                    {row.label}
                    {row.value && <>{" "}<span style={{whiteSpace: "nowrap"}}>{row.value}</span></>}
                </div>
            ))}
        </div>
    );
};

export default RetrofitTooltip;
