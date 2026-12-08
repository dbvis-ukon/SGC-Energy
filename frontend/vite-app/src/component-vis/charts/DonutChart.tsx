import React, {useEffect, useLayoutEffect, useRef, useState} from "react";

export interface DonutChartSegment {
    label: string;
    value: number;
    color: string;
    formattedValue?: string; // just the number (no unit) — falls back to raw value
}

interface DonutChartProps {
    segments: DonutChartSegment[];
    size?: number;
    thickness?: number;
    gap?: number;            // px gap between segments
    centerValue?: string;    // big number shown when nothing is selected (e.g. formatted total)
    centerUnit?: string;     // small text below the big number — stays constant regardless of selection
}

// Generic ring chart built from stroke-dasharray circles — no charting lib, reusable with any
// number of segments/colors (see SingleBarChart.tsx for the equivalent bar-chart approach).
// Hover shows a tooltip; click selects a segment (thicker ring + label above the center value)
// until clicked again.
const DonutChart: React.FC<DonutChartProps> = (
    {
        segments,
        size = 140,
        thickness = 18,
        gap = 2,
        centerValue,
        centerUnit,
    }) => {
    const containerRef = useRef<HTMLDivElement>(null);
    const tooltipRef = useRef<HTMLDivElement>(null);
    const [hoveredIndex, setHoveredIndex] = useState<number | null>(null);
    const [selectedIndex, setSelectedIndex] = useState<number | null>(null);
    const [mousePos, setMousePos] = useState<{ x: number; y: number } | null>(null);
    const [tooltipPos, setTooltipPos] = useState<{ left: number; top: number }>({left: 0, top: 0});

    const radius = (size - thickness) / 2;
    const circumference = 2 * Math.PI * radius;
    const total = segments.reduce((sum, s) => sum + s.value, 0);

    const handleMouseMove = (e: React.MouseEvent, i: number) => {
        setHoveredIndex(i);
        const rect = containerRef.current?.getBoundingClientRect();
        if (rect) setMousePos({x: e.clientX - rect.left, y: e.clientY - rect.top});
    };
    const handleMouseLeave = () => {
        setHoveredIndex(null);
        setMousePos(null);
    };
    const handleClick = (i: number) => setSelectedIndex(prev => prev === i ? null : i);

    // the sidebar sits flush against the browser window's right edge, so a chart near its edge
    // needs to flip the tooltip to the other side of the cursor instead of overflowing the window
    useLayoutEffect(() => {
        if (hoveredIndex === null || !mousePos || !containerRef.current || !tooltipRef.current) return;

        const containerRect = containerRef.current.getBoundingClientRect();
        const tooltipRect = tooltipRef.current.getBoundingClientRect();
        const margin = 8;
        const offset = 10;

        let left = mousePos.x + offset;
        if (containerRect.left + left + tooltipRect.width + margin > window.innerWidth) {
            left = mousePos.x - offset - tooltipRect.width;
        }
        left = Math.max(margin - containerRect.left, left);

        let top = mousePos.y + offset;
        if (containerRect.top + top + tooltipRect.height + margin > window.innerHeight) {
            top = mousePos.y - offset - tooltipRect.height;
        }
        top = Math.max(margin - containerRect.top, top);

        setTooltipPos({left, top});
    }, [hoveredIndex, mousePos]);

    // clicking anywhere outside the chart deselects the current segment
    useEffect(() => {
        if (selectedIndex === null) return;
        const handleOutsideClick = (e: MouseEvent) => {
            if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
                setSelectedIndex(null);
            }
        };
        document.addEventListener("click", handleOutsideClick);
        return () => document.removeEventListener("click", handleOutsideClick);
    }, [selectedIndex]);

    const selectedSegment = selectedIndex !== null ? segments[selectedIndex] : null;
    const hoveredSegment = hoveredIndex !== null ? segments[hoveredIndex] : null;

    const mainValue = selectedSegment ? (selectedSegment.formattedValue ?? String(selectedSegment.value)) : centerValue;
    // labels may contain "\n" to wrap onto a second line above the center value
    const topLabelLines = selectedSegment?.label.split("\n") ?? [];

    // min. visible arc length so tiny slivers (e.g. 0.1 of 68) still show up
    const minDash = 3;
    // ignores floating-point residue (e.g. 1e-13) from upstream calculations
    const epsilon = 1e-5;

    // reserve minDash+gap per non-zero segment, then split the rest proportionally, so a
    // clamped small segment's arc never steals space from (overlaps) its neighbor's arc
    const activeIndices: number[] = segments.map((_, i) => i).filter((i: number) => segments[i].value > epsilon);
    const sliceLengths: number[] = new Array(segments.length).fill(0);
    if (activeIndices.length > 0) {
        const minSlice = Math.min(minDash + gap, circumference / activeIndices.length);
        const pool: Set<number> = new Set(activeIndices);
        let available = circumference;
        let pinned = true;
        while (pinned) {
            pinned = false;
            const poolTotal: number = Array.from(pool).reduce((sum: number, i: number) => sum + segments[i].value, 0);
            for (const i of pool) {
                const share = (segments[i].value / poolTotal) * available;
                if (share < minSlice && pool.size > 1) {
                    sliceLengths[i] = Math.min(minSlice, available);
                    available -= sliceLengths[i];
                    pool.delete(i);
                    pinned = true;
                    break;
                }
            }
        }
        const poolTotal: number = Array.from(pool).reduce((sum: number, i: number) => sum + segments[i].value, 0);
        for (const i of pool) {
            sliceLengths[i] = poolTotal > 0 ? (segments[i].value / poolTotal) * available : 0;
        }
    }

    let cumulative = 0;
    const arcs = segments.map((seg, i) => {
        const slice = sliceLengths[i];
        const dash = Math.max(slice - gap, 0);
        const dashOffset = -cumulative;
        cumulative += slice;
        // hit-target covers the whole reserved slice (incl. gap) so hover has no dead zones
        return {seg, dash, hitDash: slice, dashOffset};
    });

    return (
        <div ref={containerRef} style={{position: "relative", width: size, height: size}}>
            <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} style={{overflow: "visible"}}>
                <g transform={`rotate(-90 ${size / 2} ${size / 2})`}>
                    {total > 0 && arcs.map(({seg, dash, dashOffset}, i) => {
                        const isSelected = selectedIndex === i;
                        const isHovered = hoveredIndex === i;
                        const isDimmed = selectedIndex !== null && !isSelected;
                        return (
                            <circle
                                key={i}
                                cx={size / 2}
                                cy={size / 2}
                                r={radius}
                                fill="none"
                                stroke={seg.color}
                                strokeWidth={isSelected || isHovered ? thickness + 3 : thickness}
                                strokeDasharray={`${dash} ${circumference - dash}`}
                                strokeDashoffset={dashOffset}
                                opacity={isDimmed ? 0.35 : 1}
                                style={{
                                    pointerEvents: "none",
                                    transition: "stroke-width 0.15s ease, opacity 0.15s ease"
                                }}
                            />
                        );
                    })}
                    {total > 0 && arcs.map(({hitDash, dashOffset}, i) => (
                        <circle
                            key={`hit-${i}`}
                            cx={size / 2}
                            cy={size / 2}
                            r={radius}
                            fill="none"
                            stroke="transparent"
                            strokeWidth={thickness}
                            strokeDasharray={`${hitDash} ${circumference - hitDash}`}
                            strokeDashoffset={dashOffset}
                            style={{cursor: "pointer"}}
                            onMouseMove={(e) => handleMouseMove(e, i)}
                            onMouseLeave={handleMouseLeave}
                            onClick={() => handleClick(i)}
                        />
                    ))}
                </g>
                {topLabelLines.length === 1 && (
                    <text x="50%" y="34%" textAnchor="middle" dominantBaseline="middle" fontSize={11} fill="#aaa">
                        {topLabelLines[0]}
                    </text>
                )}
                {topLabelLines.length === 2 && (
                    <>
                        <text x="50%" y="26%" textAnchor="middle" dominantBaseline="middle" fontSize={11} fill="#aaa">
                            {topLabelLines[0]}
                        </text>
                        <text x="50%" y="37%" textAnchor="middle" dominantBaseline="middle" fontSize={11} fill="#aaa">
                            {topLabelLines[1]}
                        </text>
                    </>
                )}
                {mainValue && (
                    <text x="50%" y="50%" textAnchor="middle" dominantBaseline="middle" fontSize={16} fontWeight={600}
                          fill="#fff">
                        {mainValue}
                    </text>
                )}
                {centerUnit && (
                    <text x="50%" y="63%" textAnchor="middle" dominantBaseline="middle" fontSize={11} fill="#aaa">
                        {centerUnit}
                    </text>
                )}
            </svg>
            {hoveredSegment && mousePos && (
                <div ref={tooltipRef} style={{
                    position: "absolute",
                    left: tooltipPos.left,
                    top: tooltipPos.top,
                    background: "rgba(0,0,0,0.85)",
                    color: "#fff",
                    fontSize: 12,
                    padding: "4px 8px",
                    borderRadius: 4,
                    pointerEvents: "none",
                    whiteSpace: "nowrap",
                    zIndex: 10,
                }}>
                    {hoveredSegment.label.replace("\n", " ")}: {hoveredSegment.formattedValue ?? hoveredSegment.value}{centerUnit ? ` ${centerUnit}` : ""}
                </div>
            )}
        </div>
    );
};

export default DonutChart;
