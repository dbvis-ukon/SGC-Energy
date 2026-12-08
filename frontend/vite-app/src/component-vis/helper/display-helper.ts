import {HexToRGBColors, interpolateMultiStopColor} from "./color-helper.ts";
import {Color} from "@deck.gl/core";
import {CleanAddress} from "../../api-handler/backend-data-types.ts";

export type ColorValueHex = `#${string}`;

//TODO: move to color-helper

const ENERGY_DEMAND_COLORS: { max: number; color: ColorValueHex }[] = [
    {max: 30, color: "#008000"}, // A+
    {max: 50, color: "#00b050"}, // A
    {max: 75, color: "#92d050"}, // B
    {max: 100, color: "#ffff00"}, // C
    {max: 130, color: "#ffc000"}, // D
    {max: 160, color: "#ff9900"}, // E
    {max: 200, color: "#ff6600"}, // F
    {max: 250, color: "#ff0000"}, // G
];

export const getEnergyDemandColor = (value: number): ColorValueHex => {
    return ENERGY_DEMAND_COLORS.find(e => value <= e.max)?.color ?? "#c00000"; // H
};

// Same color stops as getEnergyDemandColor (Energieausweis A+ to H), reversed so left-to-right
// matches the retrofit-progress slider's axis: 0% = unrenovated (high heat demand, red/H) on the
// left, 100% = fully renovated (low heat demand, green/A+) on the right.
export const RETROFIT_PROGRESS_GRADIENT_STOPS: ColorValueHex[] =
    [...ENERGY_DEMAND_COLORS.map(e => e.color), "#c00000" as ColorValueHex].reverse();

export const RETROFIT_PROGRESS_GRADIENT_CSS =
    `linear-gradient(to right, ${RETROFIT_PROGRESS_GRADIENT_STOPS.join(', ')})`;

export const getEnergyTextColor = (hexColor: string): string => {
    const r = parseInt(hexColor.slice(1, 3), 16);
    const g = parseInt(hexColor.slice(3, 5), 16);
    const b = parseInt(hexColor.slice(5, 7), 16);
    const brightness = (r * 299 + g * 587 + b * 114) / 1000;
    return brightness > 128 ? "#000000" : "#ffffff";
};


// Colors a building by its specific heat demand (kWh/m²/a), using the same energy-performance-certificate
// color bands (A+ to H) as the retrofit calculator.
export const getRetrofitColor = (conspt_h_kwh_per_sqm: number): Color => {
    return HexToRGBColors(getEnergyDemandColor(conspt_h_kwh_per_sqm))
}

const RETROFIT_PROGRESS_GRADIENT_COLORS: Color[] = RETROFIT_PROGRESS_GRADIENT_STOPS.map(HexToRGBColors)

// Colors a cluster's plots by its retrofit-progress fraction [0, 1] (0 = unrenovated, 1 = fully renovated)
export const getRetrofitProgressColor = (x_retro: number): Color => {
    return interpolateMultiStopColor(RETROFIT_PROGRESS_GRADIENT_COLORS, x_retro)
}


// Formats the storey count for display: part range if known, else the norm n_f.
export const formatStoreys = (house: { n_f: number, part_storeys: Record<string, number> }): string => {
    const storeys = Object.values(house.part_storeys);
    if (storeys.length === 0) return `${house.n_f}`;
    const min = Math.min(...storeys);
    const max = Math.max(...storeys);
    return min === max ? `${max}` : `${min}–${max}`;
}

// Builds the display name of an address, mirrors get_address_name() in opt.
export const formatAddress = (address: CleanAddress, noAddressLabel: string, extraBuildingLabel: string): string => {
    if (address.source === "none") return noAddressLabel;
    const name = `${address.street} ${address.number}${address.addendum ?? ''}`;
    return address.source === "plot" ? `${name} (${extraBuildingLabel})` : name;
}

// Sorts items by street, house number and addendum; items without address go last.
export const sortByAddress = <T, >(items: T[], getAddress: (item: T) => CleanAddress | undefined): T[] => {
    const cmpText = (a: string, b: string) => a.localeCompare(b, undefined, {sensitivity: 'base'});
    const validAddress = (item: T) => {
        const address = getAddress(item);
        return address?.source === "none" ? undefined : address;
    };

    return [...items].sort((a, b) => {
        const pa = validAddress(a);
        const pb = validAddress(b);
        if (!pa || !pb) return (pa ? 0 : 1) - (pb ? 0 : 1);

        const streetCmp = cmpText(pa.street ?? '', pb.street ?? '');
        if (streetCmp !== 0) return streetCmp;

        if (pa.number !== pb.number) return pa.number - pb.number;

        // no addendum before any addendum
        const addendumCmp = pa.addendum && pb.addendum
            ? cmpText(pa.addendum, pb.addendum)
            : (pa.addendum ? 1 : 0) - (pb.addendum ? 1 : 0);
        if (addendumCmp !== 0) return addendumCmp;

        // own address before a plot address
        return (pa.source === "plot" ? 1 : 0) - (pb.source === "plot" ? 1 : 0);
    });
}