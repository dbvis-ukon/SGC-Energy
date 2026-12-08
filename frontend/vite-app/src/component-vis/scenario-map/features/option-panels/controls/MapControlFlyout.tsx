import React from "react";
import type {ThemeConfig} from "antd";
import {ConfigProvider} from "antd";
import {FLYOUT_GAP, GLASS, HAIRLINE, LABEL_DIM,} from "../helper/map-control-styles.ts";
import {useMapEncodingContext} from "../../../contexts/interaction/encoding-context/MapEncodingContextManager.tsx";

/**
 * antd components rendered on dark glass. Scoped to the flyout so it doesn't
 * leak into the sidebar.
 */
export const flyoutTheme: ThemeConfig = {
    components: {
        Segmented: {
            trackBg: 'rgba(255,255,255,0.15)',
            itemColor: 'rgba(255,255,255,0.85)',
            itemHoverColor: '#fff',
            itemHoverBg: 'rgba(255,255,255,0.15)',
            itemSelectedBg: '#1677ff',
            itemSelectedColor: '#fff',
        },
        Slider: {
            railBg: 'rgba(255,255,255,0.20)',
            railHoverBg: 'rgba(255,255,255,0.28)',
        },
    },
};

export interface MapControlFlyoutProps {
    /** Must match the `controls` prop of the button that opens it. */
    id: string;
    open: boolean;
    children: React.ReactNode;
    width?: number;
    /** visible map space, measured by the stack: the flyout scrolls (with a visible scrollbar) past this height */
    maxHeight?: number;
    maxWidth?: number;
}

/**
 * Opens to the left of its slot. Stays mounted so it can animate, but is
 * inert while closed.
 *
 * Expects a `position: relative` wrapper around the button + flyout pair.
 */
export const MapControlFlyout: React.FC<MapControlFlyoutProps> = (
    {
        id,
        open,
        children,
        width = 260,
        maxHeight,
        maxWidth,
    }) => {
    const {controlPx} = useMapEncodingContext();
    const scrollRef = React.useRef<HTMLDivElement>(null);
    // overlay scrollbars (phones) are invisible until touched, a fade at the bottom shows there is more
    const [moreBelow, setMoreBelow] = React.useState(false);
    const updateMoreBelow = React.useCallback(() => {
        const el = scrollRef.current;
        if (el) setMoreBelow(el.scrollHeight - el.scrollTop - el.clientHeight > 2);
    }, []);
    React.useLayoutEffect(updateMoreBelow, [updateMoreBelow, open, maxHeight, children]);

    return (
    <div
        id={id}
        ref={scrollRef}
        role="dialog"
        aria-hidden={!open}
        onPointerDown={e => e.stopPropagation()}
        onScroll={updateMoreBelow}
        className="map-control-flyout"
        style={{
            ...GLASS,
            position: 'absolute',
            top: 0,
            right: controlPx + FLYOUT_GAP,
            width,
            maxWidth,
            maxHeight,
            overflowY: 'auto',
            overscrollBehavior: 'contain', // scrolling the flyout must not scroll the page
            scrollbarWidth: 'thin',
            scrollbarColor: 'rgba(255,255,255,0.45) transparent',
            boxSizing: 'border-box',
            borderRadius: 6,
            padding: '12px 14px',
            fontSize: 13,
            display: 'flex',
            flexDirection: 'column',
            gap: 12,
            opacity: open ? 1 : 0,
            transform: open ? 'translateX(0)' : 'translateX(6px)',
            visibility: open ? 'visible' : 'hidden',
            pointerEvents: open ? 'auto' : 'none',
            transition: 'opacity 160ms ease-out, transform 160ms ease-out, visibility 160ms',
        }}
    >
        <ConfigProvider theme={flyoutTheme}>
            {children}
        </ConfigProvider>
        {moreBelow && (
            <div aria-hidden style={{
                position: 'sticky',
                bottom: -12, // sits on the flyout's bottom padding
                flexShrink: 0,
                height: 28,
                marginTop: -28,
                marginBottom: -12,
                marginInline: -14,
                pointerEvents: 'none',
                background: 'linear-gradient(to bottom, rgba(0,0,0,0), rgba(0,0,0,0.85))',
            }}/>
        )}
    </div>
    );
};

/* ---------- content primitives ---------- */

export const FlyoutSection: React.FC<{ title?: string; children: React.ReactNode }> = (
    {title, children}) => (
    <section style={{display: 'flex', flexDirection: 'column', gap: 8}}>
        {title && (
            <div style={{fontSize: 12, color: LABEL_DIM}}>{title}</div>
        )}
        {children}
    </section>
);

export const FlyoutDivider: React.FC = () => (
    <div style={{height: 1, background: HAIRLINE, margin: '0 -14px'}}/>
);

/** Label on the left, control (Switch, Segmented, Slider…) on the right. */
export const FlyoutRow: React.FC<{ label: React.ReactNode; children: React.ReactNode }> = (
    {label, children}) => (
    <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        gap: 16,
        minHeight: 24,
    }}>
        <span>{label}</span>
        {children}
    </div>
);

export interface FlyoutChoiceProps {
    label: string;
    selected: boolean;
    onSelect: () => void;
    disabled?: boolean;
}

/**
 * One option in an exclusive list. Scales past the two encodings you have now
 * better than a Segmented control does.
 */
export const FlyoutChoice: React.FC<FlyoutChoiceProps> = (
    {label, selected, onSelect, disabled = false}) => {

    const [hovered, setHovered] = React.useState(false);

    return (
        <button
            type="button"
            role="radio"
            aria-checked={selected}
            disabled={disabled}
            onClick={onSelect}
            onPointerEnter={() => setHovered(true)}
            onPointerLeave={() => setHovered(false)}
            style={{
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                width: '100%',
                padding: '6px 8px',
                margin: 0,
                border: selected ? '1px solid #899FBD' : 'none',
                borderRadius: 4,
                background: selected
                    ? '#344a68'
                    : hovered ? '#FFFFFF40' : 'transparent',
                color: disabled ? '#5a5a5a' : '#fff',
                fontSize: 13,
                textAlign: 'left',
                cursor: disabled ? 'not-allowed' : 'pointer',
                transition: 'background 140ms ease-out',
            }}
        >
            <span style={{
                width: 6,
                height: 6,
                borderRadius: '50%',
                flex: '0 0 auto',
                background: selected ? '#1677ff' : 'rgba(255,255,255,0.3)',
            }}/>
            {label}
        </button>
    );
};

export default MapControlFlyout;
