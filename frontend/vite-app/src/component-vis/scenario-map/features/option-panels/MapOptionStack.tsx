import React, {useCallback, useEffect, useLayoutEffect, useRef, useState} from "react";
import {AppstoreOutlined} from "@ant-design/icons";

import {MapCompassControl} from "./controls/MapCompassControl.tsx";
import {MapControlButton} from "./MapControlButton.tsx";
import {MapControlFlyout} from "./controls/MapControlFlyout.tsx";
import {MapDisplayOptions} from "./controls/MapDisplayOptions.tsx";
import {
    CONTROL_ICON_RATIO,
    CONTROL_SPACINGS,
    FLYOUT_EDGE_MARGIN,
    FLYOUT_GAP,
} from "./helper/map-control-styles.ts";
import {useMapEncodingContext} from "../../contexts/interaction/encoding-context/MapEncodingContextManager.tsx";
import MapBackButton from "./controls/MapBackButton.tsx";
import Map3DToggle from "./controls/Map3DToggle.tsx";
import {useScopeState} from "../../../../global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {ScopeLevel} from "../../../../global-data-handler/semantic-scope/scope-levels.ts";
//import {useTranslationContext} from "../../../../translation-handler/translation-context.tsx";

/** Add a key here for every new flyout; only one is ever open. */
export type MapControlPanelKey = 'display';

export interface MapOptionStackProps {
    sideBarWidth: number;
}

export const MapOptionStack: React.FC<MapOptionStackProps> = (
    {
        sideBarWidth,
    }) => {

    //const {t, tl} = useTranslationContext();
    const rootRef = useRef<HTMLDivElement>(null);
    const [openPanel, setOpenPanel] = useState<MapControlPanelKey | null>(null);

    // the quarter overview only shows outlines, 3D buildings have nothing to act on there
    // (the display options stay, they hold the button size)
    const {scope} = useScopeState();
    const showQuarterControls = scope.level !== ScopeLevel.QuarterOverview;
    const {controlPx, mapControlSize} = useMapEncodingContext();
    const spacing = CONTROL_SPACINGS[mapControlSize];

    // the flyout may not run past the visible map (phones): measured from the options slot to the map container
    const displaySlotRef = useRef<HTMLDivElement>(null);
    const [flyoutLimits, setFlyoutLimits] = useState<{ maxHeight: number; maxWidth: number }>();
    const measureFlyout = useCallback(() => {
        const slot = displaySlotRef.current?.getBoundingClientRect();
        const container = rootRef.current?.parentElement?.getBoundingClientRect();
        if (!slot || !container) return;
        setFlyoutLimits({
            maxHeight: Math.max(120, container.bottom - slot.top - FLYOUT_EDGE_MARGIN - 20), // 20: attribution bar
            maxWidth: Math.max(160, slot.left - FLYOUT_GAP - container.left - FLYOUT_EDGE_MARGIN),
        });
    }, []);
    useLayoutEffect(() => {
        if (!openPanel) return;
        measureFlyout();
        // sidebar width and button size animate (≤ 200ms), measure again once they've settled
        const settled = window.setTimeout(measureFlyout, 250);
        window.addEventListener('resize', measureFlyout);
        return () => {
            window.clearTimeout(settled);
            window.removeEventListener('resize', measureFlyout);
        };
    }, [openPanel, measureFlyout, sideBarWidth, controlPx, showQuarterControls]);

    const togglePanel = useCallback((key: MapControlPanelKey) => {
        setOpenPanel(curr => (curr === key ? null : key));
    }, []);

    // close on outside click / Escape
    useEffect(() => {
        if (!openPanel) return;

        const onPointerDown = (e: PointerEvent) => {
            if (!rootRef.current?.contains(e.target as Node)) setOpenPanel(null);
        };
        const onKeyDown = (e: KeyboardEvent) => {
            if (e.key === 'Escape') setOpenPanel(null);
        };

        document.addEventListener('pointerdown', onPointerDown);
        document.addEventListener('keydown', onKeyDown);
        return () => {
            document.removeEventListener('pointerdown', onPointerDown);
            document.removeEventListener('keydown', onKeyDown);
        };
    }, [openPanel]);


    return (
        <div
            ref={rootRef}
            style={{
                position: 'absolute',
                top: spacing.top,
                right: sideBarWidth + spacing.right,
                zIndex: 2000,
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'flex-end',
                gap: spacing.gap,
                transition: 'right 0.2s ease, top 0.2s ease, gap 0.2s ease',
                // the stack itself is transparent to the map; each control opts back in
                pointerEvents: 'none',
            }}
        >
            {/* slot 1: back Button (keeps its height, so the compass never jumps) */}
            <MapBackButton/>

            {/* slot 2: compass */}
            <MapCompassControl/>

            {/* slot 3 — display options, also in the quarter overview (button size). Copy this block for further flyout buttons. */}
            <div ref={displaySlotRef} style={{position: 'relative', pointerEvents: 'auto'}}>
                <MapControlButton
                    label={"options"}
                    onClick={() => togglePanel('display')}
                    active={openPanel === 'display'}
                    expanded={openPanel === 'display'}
                    controls="map-controls-display"
                >
                    <AppstoreOutlined style={{fontSize: Math.round(controlPx * CONTROL_ICON_RATIO)}}/>
                </MapControlButton>

                <MapControlFlyout
                    id="map-controls-display"
                    open={openPanel === 'display'}
                    maxHeight={flyoutLimits?.maxHeight}
                    maxWidth={flyoutLimits?.maxWidth}
                >
                    <MapDisplayOptions showQuarterOptions={showQuarterControls}/>
                </MapControlFlyout>
            </div>

            {/* slot 4: 3D toggle */}
            {showQuarterControls && <Map3DToggle/>}
        </div>
    );
};

export default MapOptionStack;
