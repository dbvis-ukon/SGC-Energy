import React, {useCallback, useEffect, useMemo, useRef} from "react";
import {useMapCameraContext, useMapViewportContext} from "../../contexts/camera/MapCameraContextManager.tsx";
import {lngLatToWorld} from '@math.gl/web-mercator';
import {useHoverActions} from "../../contexts/interaction/HoverContext.tsx";
import {BadgeAnchor, BadgeKind, getLayerIdFromAnchor} from "./badge-helper.ts";
import {BadgeSlot} from "./BadgeSlot.tsx";
import {useBadgeAnchors} from "./badge-anchors.ts";
import {ClusterBadgeBody} from "./content-components/ClusterBadgeBody.tsx";
import {useDataInfoContentContext} from "../../contexts/data/derived/DataInfoContentContextManager.tsx";
import {DataStatus} from "../../../../global-data-handler/data-helper.ts";
import {useScopeActions} from "../../../../global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {cameraMoveToCluster} from "../data-layer-builder/cluster-layer/cluster-interactions.ts";
import {ViewportSnapshot} from "../../contexts/camera/camera-helper.ts";
import {useMapEncodingContext} from "../../contexts/interaction/encoding-context/MapEncodingContextManager.tsx";


export const BadgeOverlay: React.FC = () => {
    const clusterAnchors = useBadgeAnchors();              // at most reacting to quarter changes
    const {clusterContentLookup, scenarioContentStatus} = useDataInfoContentContext();         // scenario-volatile
    // edit mode and other more high frequency changes are handled in the respective child badge component

    const {showBadges} = useMapEncodingContext();

    const {subscribe} = useMapViewportContext();
    const {onHoverId} = useHoverActions();

    const {drillTo} = useScopeActions();
    const {flyTo} = useMapCameraContext();

    const nodeRefs = useRef(new Map<string, HTMLElement>());

    // Camera-independent — recomputed only when the anchor set changes.
    const worldPositions = useMemo(
        () => clusterAnchors.map(a => ({key: a.key, world: lngLatToWorld(a.position)})),
        [clusterAnchors],
    );

    useEffect(() => {
        let pending: ViewportSnapshot | null = null;
        let raf = 0;

        const flush = () => {
            raf = 0;
            const snap = pending;
            pending = null;
            if (!snap) return;

            const {viewState, width, height} = snap;
            const scale = Math.pow(2, viewState.zoom);
            const [cx, cy] = lngLatToWorld([viewState.longitude, viewState.latitude]);
            const rad = (viewState.bearing ?? 0) * Math.PI / 180;
            const cos = Math.cos(rad), sin = Math.sin(rad);

            for (const p of worldPositions) {
                const el = nodeRefs.current.get(p.key);
                if (!el) continue;
                const dx = (p.world[0] - cx) * scale;
                const dy = (p.world[1] - cy) * scale;
                const x = dx * cos - dy * sin + width / 2;
                const y = -(dx * sin + dy * cos) + height / 2;
                el.style.transform = `translate3d(${x}px, ${y}px, 0) translate(-50%, -100%)`;
            }
        };

        const unsubscribe = subscribe(snap => {
            pending = snap;
            if (!raf) raf = requestAnimationFrame(flush);
        });

        return () => {
            unsubscribe();
            if (raf) cancelAnimationFrame(raf);
        };
    }, [subscribe, worldPositions]);

    const setNodeRef = useCallback((key: string, el: HTMLElement | null) => {
        if (el) nodeRefs.current.set(key, el);
        else nodeRefs.current.delete(key);
    }, []);


    const handleEnter: (anchor: BadgeAnchor) => void = useCallback((anchor: BadgeAnchor) => {
        onHoverId(getLayerIdFromAnchor(anchor), anchor.id);
    }, [onHoverId]);

    const handleLeave: (anchor: BadgeAnchor) => void = useCallback((anchor: BadgeAnchor) => {
        onHoverId(getLayerIdFromAnchor(anchor), null);
    }, [onHoverId]);

    const handleClick: (anchor: BadgeAnchor) => void = useCallback((anchor: BadgeAnchor) => {
        if (anchor.kind === BadgeKind.Cluster) {
            const {latitude, longitude} = clusterContentLookup[anchor.id].targetCoord;
            cameraMoveToCluster(anchor.id, drillTo, flyTo, latitude, longitude)
        }
    }, [clusterContentLookup, drillTo, flyTo])

    return (
        <div style={{position: 'absolute', inset: 0, pointerEvents: 'none', overflow: 'hidden'}}>
            <>
                {clusterAnchors.map(anchor => (
                    <BadgeSlot
                        key={anchor.key}
                        anchor={anchor}
                        setNodeRef={setNodeRef}
                        onEnter={handleEnter}
                        onLeave={handleLeave}
                        onClick={handleClick}
                    >
                        {showBadges && anchor.kind === BadgeKind.Cluster && scenarioContentStatus === DataStatus.ready && (
                            <ClusterBadgeBody content={clusterContentLookup[anchor.id]}/>
                        )}
                    </BadgeSlot>
                ))}
            </>
        </div>
    );
};