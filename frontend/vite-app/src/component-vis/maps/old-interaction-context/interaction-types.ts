import type { PickingInfo } from '@deck.gl/core';


export type HighlightState = Map<string, Set<string>>;

// function signatures for interaction handlers
export type IsHighlighted = (layerId: string, id: string) => boolean;
export type IdHoverHandler = (layerId: string, id: string | null, info?: PickingInfo) => void;
export type IdClickHandler = (layerId: string, id: string, info?: PickingInfo) => void;

export type SelectionUpdateMode = 'toggle' | 'append' | 'remove';

export type MapTooltipType = {
    x: number,
    y: number,
    title?: string;
    lines?: BaseDisplayText[];
}

export type BaseDisplayText = { label: string; value: string }
