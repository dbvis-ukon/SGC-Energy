import React, {useCallback, useEffect, useRef, useState} from 'react';
import DeckGL from '@deck.gl/react';
import {DeckProps, FlyToInterpolator, MapView, MapViewState, ViewStateChangeParameters} from '@deck.gl/core';
import {useLayerContext} from "../map-vis/LayerContextManager.tsx";
import {usePointerPositionContext} from "../contexts/interaction/PointerPositionContext.tsx";
import {useMapCameraContext} from "../contexts/camera/MapCameraContextManager.tsx";
import {useHoverActions} from "../contexts/interaction/HoverContext.tsx";


// Module scope: a new MapView instance render makes deck rebuild its viewport.
const MAP_VIEW = new MapView({repeat: false});

interface DeckGLBasicMapProps {
    onLoad?: () => void;
    children: React.ReactNode
}

const DeckGLBasicMap: React.FC<DeckGLBasicMapProps> = ({onLoad, children}) => {
    const {layers} = useLayerContext();
    const {clearHover} = useHoverActions();
    const {trackPointer} = usePointerPositionContext();

    const {initViewState, applyViewStateConstraints, target, publishViewport} = useMapCameraContext();
    const [viewState, setViewState] = useState<MapViewState>(initViewState);
    const [size, setSize] = useState({width: 0, height: 0});

    // measured on the wrapper and not via deck's onResize: deck first reports the canvas default (300x150),
    // which made the first quarter fit land far too zoomed out
    const wrapperRef = useRef<HTMLDivElement>(null);
    useEffect(() => {
        const el = wrapperRef.current;
        if (!el) return;
        const observer = new ResizeObserver(([entry]) => {
            const width = Math.round(entry.contentRect.width);
            const height = Math.round(entry.contentRect.height);
            setSize(prev => (prev.width === width && prev.height === height ? prev : {width, height}));
        });
        observer.observe(el);
        return () => observer.disconnect();
    }, []);

    useEffect(() => {
        if (size.width === 0 || size.height === 0) return;
        publishViewport({viewState, ...size});
    }, [viewState, size, publishViewport]);


    // Guards the clamp: an interpolated fly-to must not be re-clamped mid-flight.
    const isFlying = useRef(false);

    useEffect(() => {
        if (!target) return;
        const moveTo = (vs: MapViewState): MapViewState => ({
            ...vs,
            longitude: target.longitude ?? vs.longitude,
            latitude: target.latitude ?? vs.latitude,
            zoom: target.zoom !== undefined
                ? Math.min(vs.maxZoom ?? 24, Math.max(vs.minZoom ?? 0, target.zoom))
                : vs.zoom,
            bearing: target.bearing ?? vs.bearing,
        });
        if (target.instant) {
            isFlying.current = false;
            setViewState(vs => ({...moveTo(vs), transitionDuration: 0}));
            return;
        }
        isFlying.current = true;
        setViewState(vs => ({
            ...moveTo(vs),
            transitionDuration: 400,
            transitionInterpolator: new FlyToInterpolator(),
            onTransitionEnd: () => {
                isFlying.current = false;
            },
            onTransitionInterrupt: () => {
                isFlying.current = false;
            },
        }));
    }, [target]);

    const onViewStateChange = useCallback(
        ({viewState: vs, interactionState}: ViewStateChangeParameters<MapViewState>) => {
            setViewState(isFlying.current && !interactionState?.isDragging ? vs : applyViewStateConstraints(vs));
        },
        [applyViewStateConstraints],
    );

    const getCursor = useCallback<NonNullable<DeckProps['getCursor']>>(
        ({isDragging, isHovering}) =>
            isDragging ? 'grabbing' : isHovering ? 'pointer' : 'grab',
        [],
    );

    // onAfterRender fires every frame — only the first one is a "load".
    const hasLoaded = useRef(false);
    const handleAfterRender = useCallback(() => {
        if (hasLoaded.current) return;
        hasLoaded.current = true;
        onLoad?.();
    }, [onLoad]);

    return (
        <div
            ref={wrapperRef}
            style={{width: '100%', height: '100%'}}
            onPointerMove={trackPointer}
            // deck's onHover doesn't reliably fire null when the pointer leaves the canvas, so a hover would stick
            onPointerLeave={clearHover}
        >
            <DeckGL
                style={{width: '100%', height: '100%'}}
                views={MAP_VIEW}
                controller={{touchRotate: true}}
                viewState={viewState}
                onViewStateChange={onViewStateChange}
                getCursor={getCursor}
                layers={layers}
                onAfterRender={handleAfterRender}
            >
                {children}
            </DeckGL>
        </div>
    );
};

export default DeckGLBasicMap;