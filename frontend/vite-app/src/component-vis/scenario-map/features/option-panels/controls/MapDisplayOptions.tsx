import React, {useMemo} from "react";
import {Segmented, Switch} from "antd";

import {useMapEncodingContext} from "../../../contexts/interaction/encoding-context/MapEncodingContextManager.tsx";
import {useTranslationContext} from "../../../../../translation-handler/translation-context.tsx";
import {
    MapDataColorEncodingType,
    MapDataThemeNamingMap,
} from "../../../contexts/interaction/encoding-context/map-encoding-types.ts";
import {FlyoutChoice, FlyoutDivider, FlyoutRow, FlyoutSection,} from "./MapControlFlyout.tsx";
import {BadgeIconSize} from "../../../map-vis/data-badge-builder/icons/icon-helper.ts";
import {MapControlSize} from "../helper/map-control-styles.ts";

// as <img> like in MapLegend: the inline SVG components break their gradient ids outside the badges (icon-helper.ts)
import HeatPumpIconURL from '../../../../../assets/map-icons/thunder-bolt-icon.svg'
import DistrictHeatIconURL from '../../../../../assets/map-icons/home-heating-icon.svg'

/**
 * Everything that used to live in MapEncodingSelector and NetworkToggle.
 * Add a FlyoutSection per new group; the flyout scrolls nothing, so keep it short
 * or give the flyout a maxHeight + overflowY.
 */
export interface MapDisplayOptionsProps {
    /** inside a quarter; the quarter overview only gets the button size, the rest has nothing to act on there */
    showQuarterOptions: boolean;
}

export const MapDisplayOptions: React.FC<MapDisplayOptionsProps> = ({showQuarterOptions}) => {

    const {t, tl} = useTranslationContext();
    const {
        mapDataColorEncoding, setMapDataColorEncoding,
        networkCarrier, setNetworkCarrier,
        showNetwork, setShowNetwork,
        showBadges, setShowBadges,
        badgeIconSize, setBadgeIconSize,
        mapControlSize, setMapControlSize,
    } = useMapEncodingContext();

    const encodingOptions = useMemo(() => ([
        MapDataColorEncodingType.all,
        // MapDataColorEncodingType.heating,
        MapDataColorEncodingType.retrofit,
    ]), []);

    const controlSizeSection = (
        <FlyoutSection title={t(tl.map.control_size_title)}>
            <Segmented
                block
                size="small"
                value={mapControlSize}
                onChange={value => setMapControlSize(value as MapControlSize)}
                options={[
                    {label: t(tl.map.tech_mix_icon_size_small), value: MapControlSize.Small},
                    {label: t(tl.map.tech_mix_icon_size_medium), value: MapControlSize.Medium},
                    {label: t(tl.map.tech_mix_icon_size_large), value: MapControlSize.Large},
                ]}
            />
        </FlyoutSection>
    );

    if (!showQuarterOptions) return controlSizeSection;

    return (
        <>
            <FlyoutSection title={t(tl.map.tech_mix_options_title)}>
                <FlyoutRow label={t(tl.map.tech_mix_icon_toggle_label)}>
                    <Switch checked={showBadges} onChange={setShowBadges} size="small"/>
                </FlyoutRow>

                {showBadges && (
                    <>
                        {/* the two technology icons in the label, so it's clear which icons this resizes */}
                        <span style={{display: 'flex', alignItems: 'center', gap: 2}}>
                            {t(tl.map.tech_mix_icon_size_label)}
                            &nbsp;(
                            <img src={HeatPumpIconURL} alt="" style={{width: 18, height: 18, padding: 0}}/>
                            <img src={DistrictHeatIconURL} alt="" style={{width: 20, height: 20, padding: 0}}/>
                            )
                        </span>
                        <Segmented
                            block
                            size="small"
                            value={badgeIconSize}
                            onChange={value => setBadgeIconSize(value as BadgeIconSize)}
                            options={[
                                {label: t(tl.map.tech_mix_icon_size_small), value: BadgeIconSize.Small},
                                {label: t(tl.map.tech_mix_icon_size_medium), value: BadgeIconSize.Medium},
                                {label: t(tl.map.tech_mix_icon_size_large), value: BadgeIconSize.Large},
                            ]}
                        />
                    </>
                )}
            </FlyoutSection>

            <FlyoutDivider/>

            <FlyoutSection title={t(tl.map.encoding_options_title)}>
                <div role="radiogroup" style={{display: 'flex', flexDirection: 'column', gap: 2}}>
                    {encodingOptions.map(option => (
                        <FlyoutChoice
                            key={option}
                            label={t(MapDataThemeNamingMap[option])}
                            selected={option === mapDataColorEncoding}
                            onSelect={() => setMapDataColorEncoding(option)}
                        />
                    ))}
                </div>
            </FlyoutSection>

            <FlyoutDivider/>

            <FlyoutSection title={t(tl.map.network_options_title)}>
                <FlyoutRow label={t(tl.map.network_toggle_label)}>
                    <Switch checked={showNetwork} onChange={setShowNetwork} size="small"/>
                </FlyoutRow>

                {showNetwork && (
                    <Segmented
                        block
                        size="small"
                        value={networkCarrier}
                        onChange={value => setNetworkCarrier(value as typeof networkCarrier)}
                        options={[
                            {label: t(tl.map.network_carrier_debug), value: 'all'},
                            {label: t(tl.map.network_carrier_elec), value: 'elec'},
                            {label: t(tl.map.network_carrier_dh), value: 'dh'},
                        ]}
                    />
                )}
            </FlyoutSection>

            <FlyoutDivider/>

            {controlSizeSection}

            {/* Future groups drop in here:
            <FlyoutDivider/>
            <FlyoutSection title={t(tl.map.buildings_label)}>
                <FlyoutRow label={...}><Switch size="small" .../></FlyoutRow>
                <FlyoutRow label={...}><Switch size="small" .../></FlyoutRow>
            </FlyoutSection>
            */}
        </>
    );
};

export default MapDisplayOptions;
