import React, {useMemo} from "react";
import {useTranslationContext} from "../../../../../translation-handler/translation-context.tsx";
import {useDataInfoContentContext} from "../../../contexts/data/derived/DataInfoContentContextManager.tsx";
import {DataStatus} from "../../../../../global-data-handler/data-helper.ts";
import {BADGE_NAMES, IconKey} from "../../../map-vis/data-badge-builder/icons/icon-helper.ts";
import {useMapEncodingContext} from "../../../contexts/interaction/encoding-context/MapEncodingContextManager.tsx";
import {TranslationPath} from "../../../../../translation-handler/translations.ts";

import HeatPumpIconURL from '../../../../../assets/map-icons/thunder-bolt-icon.svg'
import DistrictHeatIconURL from '../../../../../assets/map-icons/home-heating-icon.svg'
import OilHeatIconURL from '../../../../../assets/map-icons/oil-drop-icon.svg'
import GasHeatIconURL from '../../../../../assets/map-icons/gas-flame-icon.svg'

import UnknownIconURL from '../../../../../assets/map-icons/unknown.svg'

const BADGE_ICON_URLS: Record<IconKey, string> = {
    [IconKey.HeatPump]: HeatPumpIconURL,
    [IconKey.DistrictHeat]: DistrictHeatIconURL,
    [IconKey.OilHeating]: OilHeatIconURL,
    [IconKey.GasHeating]: GasHeatIconURL,
};


const MapLegend: React.FC = () => {

    const {showBadges} = useMapEncodingContext();
    const {scenarioContentStatus, clusterContentLookup} = useDataInfoContentContext()
    const {t} = useTranslationContext();

    const iconContents: { url: string, text: TranslationPath, size: number }[] | null = useMemo(() => {
        if (scenarioContentStatus !== DataStatus.ready) {
            return null;
        }

        const iconKeySet = new Set<IconKey>();
        for (const clusterDataInfo of Object.values(clusterContentLookup)) {
            for (const icon of clusterDataInfo.icons) {
                iconKeySet.add(icon.iconKey);
            }
        }

        return Array.from(iconKeySet).map((iconKey) => {

            return {
                url: BADGE_ICON_URLS[iconKey] ?? UnknownIconURL,
                text: BADGE_NAMES[iconKey],
                size: iconKey === IconKey.DistrictHeat ? 24 : 20
            }
        })
    }, [scenarioContentStatus, clusterContentLookup]);


    if (!showBadges || iconContents === null) return null;

    return (
        <div
            style={{
                position: 'absolute',
                top: 16,
                left: 16,
                zIndex: 2000,
                display: 'flex',
                flexDirection: 'column',
                gap: 8,
                padding: '10px 14px',
                borderRadius: 6,
                background: 'rgba(0,0,0,0.75)',
                backdropFilter: 'blur(10px)',
                WebkitBackdropFilter: 'blur(10px)',
                color: '#fff',
                boxShadow: '0 0 10px rgba(0,0,0,0.3)',
                fontSize: 13,
            }}
        >
            {iconContents.map(({url: IconURL, text: IconText, size}, index) => (
                <div key={index} style={{display: 'flex', alignItems: 'center', gap: 8}}>
                    <img src={IconURL} alt="" style={{width: size, height: size}}/>
                    <span>{t(IconText)}</span>
                </div>
            ))}
        </div>
    );
};

export default MapLegend;
