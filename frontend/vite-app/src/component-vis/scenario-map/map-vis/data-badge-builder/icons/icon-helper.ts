import React from "react";

import HeatPumpIcon from '../../../../../assets/map-icons/thunder-bolt-icon.svg?react'
import DistrictHeatIcon from '../../../../../assets/map-icons/home-heating-icon.svg?react'
import OilHeatIcon from '../../../../../assets/map-icons/oil-drop-icon.svg?react'
import GasHeatIcon from '../../../../../assets/map-icons/gas-flame-icon.svg?react'

import UnknownIcon from '../../../../../assets/map-icons/unknown.svg?react'
import {TranslationPath} from "../../../../../translation-handler/translations.ts";


export type IconComponent = React.FC<React.SVGProps<SVGSVGElement>>;


export const IconKey = {
    HeatPump: "heatPump",
    DistrictHeat: "districtHeat",
    OilHeating: "oilHeating",
    GasHeating: "gasHeating",
} as const;

export type IconKey = (typeof IconKey)[keyof typeof IconKey];

/** Keyed by the string ClusterDataInfo carries — keeps the content builder React-free.
 * Don't use this outside Badges! There is a mean bug here, where the SVGs have gradients in their defs with id.
 * the problem is if the first ever icon in the Tree gets removed all others point towards an empty id def and we break the icons.
 * */
export const BADGE_ICONS: Record<IconKey, IconComponent> = {
    [IconKey.HeatPump]: HeatPumpIcon,
    [IconKey.DistrictHeat]: DistrictHeatIcon,
    [IconKey.OilHeating]: OilHeatIcon,
    [IconKey.GasHeating]: GasHeatIcon,
};

export const BADGE_NAMES: Record<IconKey, TranslationPath> = {
    [IconKey.HeatPump]: "map.icon_name_heat_pump",
    [IconKey.DistrictHeat]: "map.icon_name_district_heating",
    [IconKey.OilHeating]: "map.icon_name_fossil_oil",
    [IconKey.GasHeating]: "map.icon_name_fossil_gas",
};

export const FALLBACK_ICON: IconComponent = UnknownIcon;


export interface IconProps {
    iconKey: IconKey;
    /** Caption under the glyph*/
    label?: string;
    /** Drives the glyph size. Omitted means rendered at base size. */
    value?: number;
    /** Domain 'value' is normalized against. */
    domain?: [number, number];
}

/** All icons share a 24×24 viewBox with ~2 units padding, so they scale consistently. */
/** User-selectable badge icon size (map display options), default large on desktop and small on phones. */
export const BadgeIconSize = {
    Small: "small",
    Medium: "medium",
    Large: "large",
} as const;

export type BadgeIconSize = (typeof BadgeIconSize)[keyof typeof BadgeIconSize];

/** Box per icon in px, fixed so the badge doesn't reflow while the glyph scales.
 *  Small is the floor where the longest caption ("100 %") still fits under the glyph. */
export const ICON_BASE_SIZES: Record<BadgeIconSize, number> = {
    [BadgeIconSize.Small]: 32,
    [BadgeIconSize.Medium]: 44,
    [BadgeIconSize.Large]: 56,
};
export const LABEL_FONT_SIZES: Record<BadgeIconSize, number> = {
    [BadgeIconSize.Small]: 11,
    [BadgeIconSize.Medium]: 12,
    [BadgeIconSize.Large]: 13,
};
export const LABEL_HEIGHT = 14;

export const MIN_SCALE = 0.3;
export const MAX_SCALE = 1; // this messes up the CSS so leave it alone!


/**
 * Perceived area grows as the square of linear size, so the value is
 * square-rooted before mapping — otherwise large values read as far larger
 * than they are.
 */
export const iconScaleFor = (value: number, [lo, hi]: [number, number]): number => {
    if (!Number.isFinite(value) || hi <= lo) return 1;
    const t = Math.min(1, Math.max(0, (value - lo) / (hi - lo)));
    return MIN_SCALE + Math.sqrt(t) * (MAX_SCALE - MIN_SCALE);
};