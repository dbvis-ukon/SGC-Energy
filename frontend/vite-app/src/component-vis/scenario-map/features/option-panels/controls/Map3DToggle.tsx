import React, {useCallback, useState} from "react";
import {useTranslationContext} from "../../../../../translation-handler/translation-context.tsx";
import MapControlButton from "../MapControlButton.tsx";
import {useMapEncodingContext} from "../../../contexts/interaction/encoding-context/MapEncodingContextManager.tsx";
import Show3DIcon from "../helper/Show3DIcon.tsx";

export interface Map3dToggleProps {
    _?: string
}


export const Map3DToggle: React.FC<Map3dToggleProps> = () => {

    const {t, tl} = useTranslationContext()
    const {show3DBuildings, setShow3DBuildings, controlPx} = useMapEncodingContext()
    const [hovered, setHovered] = useState(false);

    const toggle = useCallback(
        () => setShow3DBuildings(!show3DBuildings),
        [show3DBuildings, setShow3DBuildings],
    );

    // hover always shows the preview frame, whichever way the toggle is pointing
    const iconState = hovered ? 'preview' : show3DBuildings ? 'extruded' : 'flat';

    return (
        <MapControlButton
            label={t(show3DBuildings ? tl.map.show_flat : tl.map.show_3D)}
            onClick={toggle}
            onHoverChange={setHovered}
            active={show3DBuildings}
            pressed={show3DBuildings}
            hideNativeTooltip
        >
            <Show3DIcon state={iconState} size={Math.round(controlPx * 0.48)}/>
        </MapControlButton>

    );
};

export default Map3DToggle;
