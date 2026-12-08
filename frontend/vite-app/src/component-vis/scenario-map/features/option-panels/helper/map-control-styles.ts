import type {CSSProperties} from "react";

/** User-selectable size of the round map buttons (display options), small on phones and large on desktop by default. */
export const MapControlSize = {
    Small: "small",
    Medium: "medium",
    Large: "large",
} as const;

export type MapControlSize = (typeof MapControlSize)[keyof typeof MapControlSize];

/** Diameter of the round buttons in the stack, per size. */
export const CONTROL_SIZES: Record<MapControlSize, number> = {
    [MapControlSize.Small]: 36,
    [MapControlSize.Medium]: 44,
    [MapControlSize.Large]: 50,
};
/** Spacing of the stack, scaled with the button size: small buttons on a phone don't need the desktop margins. */
export interface ControlSpacing {
    /** distance from the sidebar edge */
    right: number;
    /** distance from the top of the map */
    top: number;
    /** vertical gap between stacked buttons */
    gap: number;
}
export const CONTROL_SPACINGS: Record<MapControlSize, ControlSpacing> = {
    [MapControlSize.Small]: {right: 10, top: 10, gap: 6},
    [MapControlSize.Medium]: {right: 14, top: 12, gap: 7},
    [MapControlSize.Large]: {right: 20, top: 16, gap: 8},
};
/** Icon size relative to the button diameter (20px icon in the 50px button). */
export const CONTROL_ICON_RATIO = 0.4;
/** Largest diameter, for anything that only needs an upper bound. */
export const CONTROL_SIZE = CONTROL_SIZES[MapControlSize.Large];
/** Horizontal gap between a button and the flyout it opens. */
export const FLYOUT_GAP = 8;
/** Space a flyout keeps to the map edges when it's limited to the visible map. */
export const FLYOUT_EDGE_MARGIN = 12;

/** The one place the dark-glass look is defined. */
export const GLASS: CSSProperties = {
    background: 'rgba(0,0,0,0.75)',
    backdropFilter: 'blur(10px)',
    WebkitBackdropFilter: 'blur(10px)',
    boxShadow: '0 0 10px rgba(0,0,0,0.3)',
    color: '#fff',
};

export const GLASS_ACTIVE_BG = 'rgba(0,0,0,0.88)';

export const ICON_IDLE = '#fff';
export const ICON_ACTIVE = '#fff';
/** Compass needle when the map is already facing north. */
export const ICON_MUTED = '#787878';

export const HAIRLINE = 'rgba(255,255,255,0.12)';
export const LABEL_DIM = 'rgba(255,255,255,0.55)';

