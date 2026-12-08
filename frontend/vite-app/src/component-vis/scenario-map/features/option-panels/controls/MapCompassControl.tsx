import React, {useCallback, useEffect, useRef} from "react";
import {useMapCameraContext, useMapViewportContext} from "../../../contexts/camera/MapCameraContextManager.tsx";

import CompassIcon from '../../../../../assets/map-icons/compass-icon.svg?react';
import MapControlButton from "../MapControlButton.tsx";
import {ICON_MUTED} from "../helper/map-control-styles.ts";
import {useMapEncodingContext} from "../../../contexts/interaction/encoding-context/MapEncodingContextManager.tsx";

export interface CompassControlProps {
    size?: number;
}

const NEEDLE_RATIO = 0.9;
const NORTH_EPS = 0.5;   // degrees

export const MapCompassControl: React.FC<CompassControlProps> = (
    {
        size: sizeProp,
    }
) => {
    const {controlPx} = useMapEncodingContext();
    const size = sizeProp ?? controlPx;
    const {subscribe} = useMapViewportContext();
    const {flyTo} = useMapCameraContext();
    const needleRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        let pending: number | null = null;
        let last = NaN;
        let lastNorth: boolean | null = null;
        let raf = 0;

        const flush = () => {
            raf = 0;
            if (pending === null || pending === last) return;
            last = pending;

            const el = needleRef.current;
            if (!el) return;

            el.style.transform = `rotate(${-pending}deg)`;

            const delta = Math.abs(pending % 360);
            const isNorth = Math.abs(delta) < NORTH_EPS;
            if (isNorth !== lastNorth) {
                lastNorth = isNorth;
                el.style.color = isNorth ? '#787878' : '#A4A9B5';
            }
        };

        const unsubscribe = subscribe(({viewState}) => {
            pending = viewState.bearing ?? 0;
            if (!raf) raf = requestAnimationFrame(flush);
        });

        return () => {
            unsubscribe();
            if (raf) cancelAnimationFrame(raf);
        };
    }, [subscribe]);

    const resetNorth = useCallback(() => flyTo({bearing: 0}), [flyTo]);

    const needle = Math.round(size * NEEDLE_RATIO);

    return (
        <MapControlButton
            label="Reset map orientation to north"
            onClick={resetNorth}
            size={size}
        >
            {/*
              The needle sets its own colour imperatively (north vs off-north), which
              means it opts out of the button's hover colour. Drop the two lines in
              `flush` that touch `el.style.color` if you'd rather it inherit.
            */}
            <div
                ref={needleRef}
                style={{
                    width: needle,
                    height: needle,
                    color: ICON_MUTED,
                    transition: 'color 180ms ease-out',
                    willChange: 'transform',
                }}
            >
                <CompassIcon width={needle} height={needle}/>
            </div>
        </MapControlButton>

    );
};