// Available map coloring views, selectable via MapViewSelector
import {TranslationPath} from "../../../../../translation-handler/translations.ts";

export const MapDataColorEncodingType = {
    all: 'all',             // default
    heating: 'heating',
    retrofit: 'retrofit',
} as const;

export type MapDataColorEncodingType = (typeof MapDataColorEncodingType)[keyof typeof MapDataColorEncodingType];


// We use the translationPaths that usually hide behind 'tl', as they are simple dot-separated strings
export const MapDataThemeNamingMap: Record<MapDataColorEncodingType, TranslationPath> = {
    [MapDataColorEncodingType.all]: "map.encoding_heating", // map_view_all // TODO: find a good default
    [MapDataColorEncodingType.heating]: "map.encoding_heating",
    [MapDataColorEncodingType.retrofit]: "map.encoding_retrofit",
}


export const NetworkCarrierType = {
    all: 'all',
    elec: 'elec',
    dh: 'dh',
} as const;

export type NetworkCarrierType = (typeof NetworkCarrierType)[keyof typeof NetworkCarrierType];
