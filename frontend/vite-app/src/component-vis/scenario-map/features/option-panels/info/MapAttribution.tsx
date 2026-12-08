import React from "react";
import {useTranslationContext} from "../../../../../translation-handler/translation-context.tsx";
import {GLASS} from "../helper/map-control-styles.ts";
import {Ext} from "../../../../../component-ui/ui-helper/links/Links.tsx";

export interface MapAttributionProps {
    _?: string
}

/**
 * Required attribution for the CARTO basemap and the OpenStreetMap data behind it.
 * Must stay visible at all times — don't hide it behind a toggle or fade it out.
 *
 * The /copyright link is what satisfies the ODbL "make the licence findable"
 * requirement, so keep it even if you shorten the text.
 */
export const MapAttribution: React.FC<MapAttributionProps> = () => {

    const {t, tl} = useTranslationContext();

    return (
        <div
            // don't let a click on the bar start a map drag
            onPointerDown={e => e.stopPropagation()}
            style={{
                ...GLASS,
                position: 'absolute',
                bottom: 0,
                left: 0,
                zIndex: 9999,
                padding: '4px 8px',
                borderRadius: 1,
                fontSize: 11,
                lineHeight: 1.4,
                color: 'rgba(255,255,255,0.85)',
                transition: 'right 0.2s ease',
                pointerEvents: 'auto',
                whiteSpace: 'nowrap',
            }}
        >
            {t(tl.map.attribution_rendering)}{' '}©{' '}
            <Ext href="https://carto.com/attributions" variant="on-dark">CARTO</Ext>
            , {t(tl.map.attribution_data)}{' '}©{' '}
            <Ext href="https://www.openstreetmap.org/copyright" variant="on-dark">OpenStreetMap</Ext>
            {t(tl.map.attribution_contributors)}
        </div>
    );
};

export default MapAttribution;
