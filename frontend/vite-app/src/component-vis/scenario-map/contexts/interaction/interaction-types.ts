import type {PickingInfo} from '@deck.gl/core';

/** One feature under the pointer, on one layer. */
export type HoverTarget = {
    layerId: string;
    id: string;
    /** Screen position captured when the feature was entered — not tracked per pixel. */
    x: number;
    y: number;
};

/** A single (layerId, id) write. `id: null` clears that layer. */
export type HoverEntry = readonly [layerId: string, id: string | null];

export type IdHoverHandler = (layerId: string, id: string | null, info?: PickingInfo) => void;
export type IdClickHandler = (layerId: string, id: string, info?: PickingInfo) => void;

export type BatchHoverHandler = (entries: readonly HoverEntry[], info?: PickingInfo) => void;

export type BaseDisplayText = { label: string; value: string };
export type TooltipContent = { title?: string; lines?: BaseDisplayText[] };

