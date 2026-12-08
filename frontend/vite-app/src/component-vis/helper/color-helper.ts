import {Color} from "@deck.gl/core";


export const HexToRGBColors = (hexString: string): Color => {

    let h = hexString.replace('#', '')
    // Expand shorthand (#rgb or #rgba) to full form (#rrggbb[aa])
    if (h.length === 3 || h.length === 4) {
        h = h.split('').map(c => c + c).join('')
    }

    if (h.length !== 6 && h.length !== 8) {
        throw new Error(`Invalid hex color: ${hexString}`)
    }

    const r = parseInt(h.slice(0, 2), 16)
    const g = parseInt(h.slice(2, 4), 16)
    const b = parseInt(h.slice(4, 6), 16)

    if (h.length === 8) {
        const a = parseInt(h.slice(6, 8), 16)
        return [r, g, b, a]
    }

    return [r, g, b]
}

export const setOpacity = (color: Color, opacity: number): Color => {
    if (!color || !opacity || opacity > 255) return color
    return [color[0], color[1], color[2], opacity]
}

export const interpolateColor = (colorA: Color, colorB: Color, t: number): Color => {
    const clampedT = Math.min(1, Math.max(0, t))
    return [
        colorA[0] + (colorB[0] - colorA[0]) * clampedT,
        colorA[1] + (colorB[1] - colorA[1]) * clampedT,
        colorA[2] + (colorB[2] - colorA[2]) * clampedT,
    ]
}

// Same idea as interpolateColor, but across an arbitrary number of evenly-spaced stops instead of
// just two — e.g. for a multi-band gradient like RETROFIT_PROGRESS_GRADIENT_STOPS.
export const interpolateMultiStopColor = (colors: Color[], t: number): Color => {
    const clampedT = Math.min(1, Math.max(0, t))
    const segments = colors.length - 1
    const scaled = clampedT * segments
    const index = Math.min(segments - 1, Math.floor(scaled))
    return interpolateColor(colors[index], colors[index + 1], scaled - index)
}

// to show something is off
export const FALLBACK_COLOR_HEX: string = "#7F00FF";
export const FALLBACK_COLOR_RGB: Color = HexToRGBColors(FALLBACK_COLOR_HEX);

export const TRANSPARENT_COLOR_HEX: string = "#00000000";
export const TRANSPARENT_COLOR_RGB: Color = HexToRGBColors(TRANSPARENT_COLOR_HEX);

export const DEFAULT_COLOR_HEX: string = "#808080";
export const DEFAULT_COLOR_RGB: Color = HexToRGBColors(DEFAULT_COLOR_HEX);

export const RED_COLOR_HEX: string = "#ff0000";
export const RED_COLOR_RGB: Color = HexToRGBColors(RED_COLOR_HEX);

export const DEFAUlT_HIGHLIGHT_COLOR_HEX: string = "#fff";
export const DEFAULT_HIGHLIGHT_COLOR_RGB: Color = HexToRGBColors(DEFAUlT_HIGHLIGHT_COLOR_HEX);
export const DEFAUlT_DARK_HIGHLIGHT_COLOR_HEX: string = "#000";
export const DEFAULT_DARK_HIGHLIGHT_COLOR_RGB: Color = HexToRGBColors(DEFAUlT_DARK_HIGHLIGHT_COLOR_HEX);

// Cluster
export const CLUSTER_DARK_HIGHLIGHT_COLOR_HEX: string = "#80808080";
export const CLUSTER_DARK_HIGHLIGHT_COLOR_RGB: Color = HexToRGBColors(CLUSTER_DARK_HIGHLIGHT_COLOR_HEX);
export const CLUSTER_LIGHT_HIGHLIGHT_COLOR_HEX: string = "#FDFDFD80";
export const CLUSTER_LIGHT_HIGHLIGHT_COLOR_RGB: Color = HexToRGBColors(CLUSTER_LIGHT_HIGHLIGHT_COLOR_HEX);


// Network
export const EDGE_BASE_COLOR_HEX: string = "#300733";
export const EDGE_BASE_COLOR_RGB: Color = HexToRGBColors(EDGE_BASE_COLOR_HEX);
export const EDGE_LIGHT_BASE_COLOR_HEX: string = "#565C50";
export const EDGE_LIGHT_BASE_COLOR_RGB: Color = HexToRGBColors(EDGE_LIGHT_BASE_COLOR_HEX);

export const EDGE_DARK_HIGHLIGHT_COLOR_HEX: string = "#1F1F26";
export const EDGE_DARK_HIGHLIGHT_COLOR_RGB: Color = HexToRGBColors(EDGE_DARK_HIGHLIGHT_COLOR_HEX);
export const EDGE_LIGHT_HIGHLIGHT_COLOR_HEX: string = "#FDFDFD80";
export const EDGE_LIGHT_HIGHLIGHT_COLOR_RGB: Color = HexToRGBColors(EDGE_LIGHT_HIGHLIGHT_COLOR_HEX);

export const EDGE_ELEC_COLOR_HEX: string = "#D4AC00";
export const EDGE_ELEC_COLOR_RGB: Color = HexToRGBColors(EDGE_ELEC_COLOR_HEX);
export const EDGE_DH_COLOR_HEX: string = "#C0392B";
export const EDGE_DH_COLOR_RGB: Color = HexToRGBColors(EDGE_DH_COLOR_HEX);


// BaseMap / TileLayer injection colors
export const MAP_DEFAULT_TINT_GROUND_HEX: string = "#EDF2EA";
export const MAP_DEFAULT_TINT_GROUND_RGB: Color = HexToRGBColors(MAP_DEFAULT_TINT_GROUND_HEX);
export const MAP_DEFAULT_TINT_STREETS_HEX: string = "#464A40";
export const MAP_DEFAULT_TINT_STREETS_RGB: Color = HexToRGBColors(MAP_DEFAULT_TINT_STREETS_HEX);

export const MAP_INPUT_TINT_GROUND_HEX: string = "#EAECF3";
export const MAP_INPUT_TINT_GROUND_RGB: Color = HexToRGBColors(MAP_INPUT_TINT_GROUND_HEX);
export const MAP_INPUT_TINT_STREETS_HEX: string = "#000";
export const MAP_INPUT_TINT_STREETS_RGB: Color = HexToRGBColors(MAP_INPUT_TINT_STREETS_HEX);

export const MAP_BLUEPRINT_TINT_GROUND_HEX: string = "#6FC3F2";
export const MAP_BLUEPRINT_TINT_GROUND_RGB: Color = HexToRGBColors(MAP_BLUEPRINT_TINT_GROUND_HEX);
export const MAP_BLUEPRINT_TINT_STREETS_HEX: string = "#555";
export const MAP_BLUEPRINT_TINT_STREETS_RGB: Color = HexToRGBColors(MAP_BLUEPRINT_TINT_STREETS_HEX);

// Explicit Nuances from above color gradients and encoding colors, mostly used by UI elements and charts
export const OUTPUT_TRAFO_COLOR_HEX: string = "#DDBD33";
export const OUTPUT_TRAFO_COLOR_RGB: Color = HexToRGBColors(OUTPUT_TRAFO_COLOR_HEX);
export const OUTPUT_LSHP_COLOR_HEX: string = "#CD6155";
export const OUTPUT_LSHP_COLOR_RGB: Color = HexToRGBColors(OUTPUT_LSHP_COLOR_HEX);

export const OUTPUT_COST_CABLE_ELEC_COLOR_HEX: string = "#AA8A00";
export const OUTPUT_COST_CABLE_ELEC_COLOR_RGB: Color = HexToRGBColors(OUTPUT_COST_CABLE_ELEC_COLOR_HEX)
export const OUTPUT_COST_PIPE_DH_COLOR_HEX: string = "#9A2E22";
export const OUTPUT_COST_PIPE_DH_COLOR_RGB: Color = HexToRGBColors(OUTPUT_COST_PIPE_DH_COLOR_HEX)

export const OUTPUT_PUMP_OP_COLOR_HEX: string = "#7B2418";
export const OUTPUT_PUMP_OP_COLOR_RGB: Color = HexToRGBColors(OUTPUT_PUMP_OP_COLOR_HEX);


export const RETROFIT_A_PLUS_COLOR_HEX: string = "#008000";
export const RETROFIT_A_PLUS_COLOR_RGB: Color = HexToRGBColors(RETROFIT_A_PLUS_COLOR_HEX)

