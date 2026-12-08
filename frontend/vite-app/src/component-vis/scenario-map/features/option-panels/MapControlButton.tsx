import React, {useState} from "react";
import {GLASS, GLASS_ACTIVE_BG, ICON_ACTIVE, ICON_IDLE} from "./helper/map-control-styles.ts";
import {useMapEncodingContext} from "../../contexts/interaction/encoding-context/MapEncodingContextManager.tsx";

export interface MapControlButtonProps {
    /** Screen-reader name — every button in the stack is icon-only. */
    label: string;
    onClick: () => void;
    children: React.ReactNode;
    /** Diameter, defaults to the user's map button size (display options). */
    size?: number;
    /** Renders in the "on" color. Use for an open flyout, or a toggle that's on. */
    active?: boolean;
    /** Not focusable, not clickable, but still occupies its slot (used by the back button). */
    disabled?: boolean;
    /** Set together with `controls` when the button opens a flyout. */
    expanded?: boolean;
    controls?: string;
    /** Marks the button as a toggle for assistive tech. Leave undefined for actions. */
    pressed?: boolean;
    /** Lets the caller react to hover — e.g. showing an icon's preview frame. */
    onHoverChange?: (hovered: boolean) => void;
    /** Set when wrapping in an antd Tooltip, so the browser's own tooltip doesn't double up. */
    hideNativeTooltip?: boolean;
}

/**
 * The visual shell every control shares: round, dark glass, icon inherits `currentColor`.
 * Children should draw with `currentColor` so hover/active states work for free.
 */
export const MapControlButton = React.forwardRef<HTMLButtonElement, MapControlButtonProps>((
    {
        label,
        onClick,
        children,
        size,
        active = false,
        disabled = false,
        expanded,
        controls,
        pressed,
        onHoverChange,
        hideNativeTooltip = false,
        ...rest   // antd Tooltip injects its own handlers here — don't drop them
    }, ref) => {

    const [hovered, setHovered] = useState(false);
    const {controlPx} = useMapEncodingContext();
    const diameter = size ?? controlPx;

    const setHover = (next: boolean) => {
        setHovered(next);
        onHoverChange?.(next);
    };

    return (
        <button
            {...rest}
            ref={ref}
            type="button"
            aria-label={label}
            title={hideNativeTooltip ? undefined : label}
            disabled={disabled}
            aria-haspopup={controls ? 'dialog' : undefined}
            aria-expanded={controls ? expanded : undefined}
            aria-controls={controls}
            aria-pressed={pressed}
            onClick={onClick}
            // stop the map from starting a drag/rotate underneath the control
            onPointerDown={e => e.stopPropagation()}
            onPointerEnter={() => setHover(true)}
            onPointerLeave={() => setHover(false)}
            onFocus={() => setHover(true)}
            onBlur={() => setHover(false)}
            style={{
                ...GLASS,
                background: active ? GLASS_ACTIVE_BG : GLASS.background,
                width: diameter,
                height: diameter,
                flex: '0 0 auto',
                borderRadius: '50%',
                border: 'none',
                padding: 0,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                cursor: disabled ? 'default' : 'pointer',
                pointerEvents: 'auto',
                color: active || hovered ? ICON_ACTIVE : ICON_IDLE,
                transition: 'color 160ms ease-out, background 160ms ease-out, width 160ms ease-out, height 160ms ease-out',
            }}
        >
            {children}
        </button>
    );
});

MapControlButton.displayName = 'MapControlButton';

export default MapControlButton;
