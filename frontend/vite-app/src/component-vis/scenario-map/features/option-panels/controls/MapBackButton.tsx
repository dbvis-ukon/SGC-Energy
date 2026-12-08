import React, {useCallback, useMemo} from "react";
import {useTranslationContext} from "../../../../../translation-handler/translation-context.tsx";
import {CONTROL_ICON_RATIO} from "../helper/map-control-styles.ts";
import {useMapEncodingContext} from "../../../contexts/interaction/encoding-context/MapEncodingContextManager.tsx";
import {ArrowLeftOutlined} from "@ant-design/icons";
import MapControlButton from "../MapControlButton.tsx";
import {
    useScopeActions,
    useScopeState
} from "../../../../../global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {useMapCameraContext, useMapViewportContext} from "../../../contexts/camera/MapCameraContextManager.tsx";
import {
    canDrillOut,
    parentLevelOf,
    quarterIdOf,
    ScopeLevel
} from "../../../../../global-data-handler/semantic-scope/scope-levels.ts";
import {useQuarterContext} from "../../../../../global-data-handler/QuarterContext.tsx";

export interface BackButtonProps {
    _?: string
}


export const MapBackButton: React.FC<BackButtonProps> = () => {

    const {scope} = useScopeState();
    const {scopeOut} = useScopeActions();
    const {viewportRef} = useMapViewportContext();
    const {flyTo, preferredZoom} = useMapCameraContext();
    const {t, tl} = useTranslationContext();
    const {setPreviewQuarterId} = useQuarterContext();
    const {controlPx} = useMapEncodingContext();

    // every level but the quarter overview (the root) has a way back
    const showBack = useMemo(() => canDrillOut(scope), [scope])

    const onBack = useCallback(() => {
        const parentLevel = parentLevelOf(scope.level);
        if (parentLevel === ScopeLevel.QuarterOverview) {
            // back to the overview with the quarter we left picked, the camera manager flies to it
            setPreviewQuarterId(quarterIdOf(scope));
            scopeOut();
        } else if (parentLevel !== null) {
            scopeOut()

            const zoom = viewportRef.current?.viewState.zoom ?? null;
            const potentialNewZoom = preferredZoom(parentLevel) // adapted to the map width, the quarter's entry zoom for the quarter

            // seems inverted, but if there is no valid zoom we better set one while we can (also remember higher zoom means closer)
            if (zoom === null || zoom > potentialNewZoom) {
                flyTo({zoom: potentialNewZoom});
            }
        }
    }, [scope, flyTo, preferredZoom, scopeOut, viewportRef, setPreviewQuarterId])

    return (
        <div style={{
            height: controlPx,
            opacity: showBack ? 1 : 0,
            transform: showBack ? 'translateY(0)' : 'translateY(-6px)',
            transition: 'opacity 160ms ease-out, transform 160ms ease-out',
        }}>
            <MapControlButton
                label={t(tl.map.back_button)}
                disabled={!showBack}
                onClick={() => onBack?.()}
            >
                <ArrowLeftOutlined style={{fontSize: Math.round(controlPx * CONTROL_ICON_RATIO)}}/>
            </MapControlButton>
        </div>
    );
};

export default MapBackButton;
