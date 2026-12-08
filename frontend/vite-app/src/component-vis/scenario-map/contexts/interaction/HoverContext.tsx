import React, {useCallback, useMemo, useRef, useState} from 'react';
import type {BatchHoverHandler, HoverTarget, IdHoverHandler} from './interaction-types';


/** layerId -> hovered feature. Layers not under the pointer are absent. */
export type HoverStateMap = Readonly<Record<string, HoverTarget>>;

interface HoverActions {
    /**
     * Atomically set hover for exactly the layers named in `entries`; unnamed layers are untouched.
     */
    setHoverIds: BatchHoverHandler;
    /** Single-key convenience; equivalent to setHoverIds([[layerId, id]], info). */
    onHoverId: IdHoverHandler;
    clearHover: () => void;
}

const EMPTY_HOVER: HoverStateMap = Object.freeze({});

const HoverStateContext = React.createContext<HoverStateMap | undefined>(undefined);
const HoverActionsContext = React.createContext<HoverActions | undefined>(undefined);

export const useHoverStateMap = (): HoverStateMap => {
    const ctx = React.useContext(HoverStateContext);
    if (!ctx) throw new Error('useHoverMap must be used within a HoverProvider');
    return ctx;
};

export const useHoverActions = (): HoverActions => {
    const ctx = React.useContext(HoverActionsContext);
    if (!ctx) throw new Error('useHoverActions must be used within a HoverProvider');
    return ctx;
};

export const HoverProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {
    const [hovers, setHovers] = useState<HoverStateMap>(EMPTY_HOVER);

    // Mirror so the handlers never take `hovers` as a dep — that would give them a new identity on every
    // boundary crossing and rebuild every layer that captured them.
    const hoversRef = useRef<HoverStateMap>(EMPTY_HOVER);

    const setHoverIds = useCallback<BatchHoverHandler>((entries, info) => {
        const prev = hoversRef.current;
        const next: Record<string, HoverTarget> = {...prev};
        let changed = false;

        //console.log(entries)

        const x = info?.x ?? 0;
        const y = info?.y ?? 0;

        for (const [layerId, id] of entries) {
            const current = prev[layerId];

            if (!id) {
                if (current) {
                    delete next[layerId];
                    changed = true;
                }
                continue;
            }

            // Same feature, pointer just moved within it.
            if (current && current.id === id) continue;

            next[layerId] = {layerId, id, x, y};
            changed = true;
        }

        // No new object identity unless something actually moved, or every pointer event re-renders everyone.
        if (!changed) return;

        hoversRef.current = next;
        setHovers(next);
    }, []);

    const onHoverId = useCallback<IdHoverHandler>(
        (layerId, id, info) => {
            return setHoverIds([[layerId, id]], info)
        }, [setHoverIds]);

    const clearHover = useCallback(() => {
        if (hoversRef.current === EMPTY_HOVER) return;
        hoversRef.current = EMPTY_HOVER;
        setHovers(EMPTY_HOVER);
    }, []);

    // Split from state so layer-wiring consumers subscribe to a value that is stable forever.
    const actions = useMemo<HoverActions>(
        () => ({setHoverIds, onHoverId, clearHover}),
        [setHoverIds, onHoverId, clearHover],
    );

    return (
        <HoverActionsContext.Provider value={actions}>
            <HoverStateContext.Provider value={hovers}>{children}</HoverStateContext.Provider>
        </HoverActionsContext.Provider>
    );
};

/** Narrow dep for layer memos / updateTriggers: changes only when *this* layer's hover changes. */
export const useHoveredIdOnLayer = (layerId: string): string | null =>
    useHoverStateMap()[layerId]?.id ?? null;



