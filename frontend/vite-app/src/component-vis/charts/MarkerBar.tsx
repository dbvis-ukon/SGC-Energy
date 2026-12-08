import React from "react";

interface MarkerBarProps {
    value: number;          // 0-100, position of the marker along the bar
    background: string;     // CSS background for the rail (solid split, gradient, ...)
    height?: number;
    markerColor?: string;
    valueLabel?: string;    // optional text shown above the marker arrow (e.g. "37%")
}

// Generic read-only progress rail with a single marker — like a Slider but non-interactive,
// used to visualize a computed/optimized value instead of letting the user drag a handle.
// Rail styling (solid split colors, gradients, ...) is fully left to the caller, same as
// DonutChart leaves segment colors to its caller.
const MarkerBar: React.FC<MarkerBarProps> = (
    {
        value,
        background,
        height = 10,
        markerColor = "#fff",
        valueLabel,
    }) => {
    const clamped = Math.min(100, Math.max(0, value));

    return (
        <div style={{position: "relative", flex: 1, display: "flex", alignItems: "center"}}>
            <div style={{width: "100%", height, borderRadius: 2, background}}/>
            {valueLabel && (
                <div style={{
                    position: "absolute",
                    left: `${clamped}%`,
                    top: -22,
                    transform: "translateX(-50%)",
                    fontSize: 11,
                    color: "#fff",
                    whiteSpace: "nowrap",
                }}>
                    {valueLabel}
                </div>
            )}
            {/* arrow above the rail + thin line through it, both centered on the marker position */}
            <div style={{
                position: "absolute",
                left: `${clamped}%`,
                top: -6,
                transform: "translateX(-50%)",
                width: 0,
                height: 0,
                borderLeft: "5px solid transparent",
                borderRight: "5px solid transparent",
                borderTop: `6px solid ${markerColor}`,
            }}/>
            <div style={{
                position: "absolute",
                left: `calc(${clamped}% - 1px)`,
                top: -1,
                width: 2,
                height: height + 2,
                background: markerColor,
                borderRadius: 1,
            }}/>
        </div>
    );
};

export default MarkerBar;
