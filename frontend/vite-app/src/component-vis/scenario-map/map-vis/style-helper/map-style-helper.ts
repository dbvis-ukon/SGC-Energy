import {ColorForId, ColorMap, NumberForId, NumberMap, PathFlags, PointFlags, PolygonFlags} from "./map-style-types.ts";
import {Color,} from "@deck.gl/core";
import {
    DEFAULT_COLOR_RGB,
    FALLBACK_COLOR_RGB,
    setOpacity,
    TRANSPARENT_COLOR_RGB
} from "../../../helper/color-helper.ts";
import {useMemo} from "react";


export const POLYGON_DEFAULT_FLAGS: PolygonFlags = {
    filled: true,          // for picking interaction, this needs to be true, otherwise nothing is interactable
    stroked: true,
    extruded: false,
    wireframe: false,
    depthWrite: true,
    material: false, // falls back to: {ambient: 0.35, diffuse: 0.6, shininess: 32, specularColor: [0.15, 0.15, 0.15]}
    lineWidthUnits: "pixels",
    lineWidthMinPixels: 1,
};

export const PATH_DEFAULT_FLAGS: PathFlags = {
    capRounded: true,
    jointRounded: true,
    widthUnits: "pixels",
};

export const POINT_DEFAULT_FLAGS: PointFlags = {
    filled: true,
    stroked: true,
    radiusUnits: "meters",
    lineWidthUnits: "meters",
};


/** Helper for creating static lookups, ignoring the id*/
export const getDefaultColorForId = (newDefaultColor?: Color, alpha?: number): ColorForId => {
    const currColor = newDefaultColor ? newDefaultColor : DEFAULT_COLOR_RGB
    if (alpha) {
        return (_: string) => setOpacity(currColor, alpha);
    } else { // handle case where the original color already has an alpha channel
        return (_: string) => currColor;
    }
}

export const getDefaultColorMap = (elementIds: Set<string>, newDefaultColor?: Color): ColorMap => {
    const newColor: Color = newDefaultColor ?? FALLBACK_COLOR_RGB
    const newColorMap: ColorMap = {}

    for (const id of elementIds) {
        newColorMap[id] = newColor
    }
    return newColorMap;
}

export const getDefaultNumberForId = (newDefaultNumber?: number): NumberForId => {
    return (_: string) => newDefaultNumber ? newDefaultNumber : 0; // Default
}

export const getDefaultNumberMap = (elementIds: Set<string>, newDefaultNumber?: number): NumberMap => {
    const newNumber: number = newDefaultNumber ? newDefaultNumber : 0; // Default
    const newNumberMap: NumberMap = {}

    for (const id of elementIds) {
        newNumberMap[id] = newNumber
    }
    return newNumberMap;
}

/** static helpers: */
export const defaultColorForId: ColorForId = getDefaultColorForId(DEFAULT_COLOR_RGB, 0);
export const transparentColorForId: ColorForId = getDefaultColorForId(TRANSPARENT_COLOR_RGB, 0)
export const zeroNumberForId: NumberForId = getDefaultNumberForId(0)
export const oneNumberForId: NumberForId = getDefaultNumberForId(1)


/** Build from ColorMap */
export const getColorForIdFromMap = (colorMap: ColorMap, alpha?: number): ColorForId => {
    return (id: string) => setOpacity(colorMap[id] ?? FALLBACK_COLOR_RGB, alpha ?? 255)
}

/** Build from NumberMap */
export const getNumberForIdFromMap = (
    numberMap: NumberMap,
    baseline: number = 0,
    factor: number = 1,
): NumberForId => {
    // the baseline gets only applied when the number is more or equal 1,
    // otherwise we see lines that have negative values or shouldn't be there (elec in dh)
    return (id: string) => (numberMap[id] < 1 ? 0 : numberMap[id] + baseline) * factor
}


/** Feature-based is for quick testing, the actual styles should be determined by a proper LookupStyle */
export const getFeatureBasedColorFor = <T extends { id: string; color: Color }>(
    features: readonly T[],
): ColorForId => {
    const byId = new Map(features.map(f => [f.id, f.color]));
    return (id) => byId.get(id) ?? FALLBACK_COLOR_RGB;
};

export const getFeatureBasedNumberFor = <K extends PropertyKey, T extends { id: string } & Record<K, number>>(
    features: readonly T[],
    key: K,
): NumberForId => {
    const byId = new Map(features.map(f => [f.id, f[key]]));
    return (id) => byId.get(id) ?? 0; // Fallback
};

/** Tracking ids via an id set and a concatenated string for properly triggered updates*/
const EMPTY_IDS: Set<string> = new Set();

export const useIdSet = (
    id: string | null | undefined,
    related: string[] = [],
): [Set<string>, string] => {
    // TODO: properly hash this, the set already stores the ids properly so we don't need to concat all these strings
    const key = `${id === null ? '' : id}${related.length === 0 ? "" : ',' + related.sort().join(',')}`;
    //console.log(id, related, key)
    // key is the content hash for deckGL layers
    const set = useMemo(() => (key ? new Set(key.split(',')) : EMPTY_IDS), [key]);
    return [set, key] as const;
};


