import React, {useCallback, useState} from "react";
import {HighlightState, IsHighlighted, SelectionUpdateMode} from "./interaction-types";


interface LinkedInteractionContextProps {
    highlights: HighlightState;
    isHighlighted: IsHighlighted;
    setHighlightForLayer: (layerId: string, ids: Iterable<string>) => void;
    updateSelectionForLayer: (layerId: string, ids: Iterable<string>, mode?: SelectionUpdateMode) => void;
    clearHighlighting: () => void;
    clearSelection: () => void;
    triggerKeyFor: (layerId: string) => string;
}

const LinkedInteractionContext = React.createContext<LinkedInteractionContextProps | undefined>(undefined);

// Helper function
const keyFromSet = (s?: Set<string>) => (s && s.size ? [...s].sort().join('|') : '');


export const LinkedInteractionProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {

    // hover/temporary highlight
    const [highlights, setHighlights] = useState<HighlightState>(new Map());
    // persistent selection via clicks
    const [selections, setSelections] = useState<HighlightState>(new Map());

    // selection-aware highlight: selection wins
    const isSelected = useCallback<IsHighlighted>((layerId, id) => {
        const s = selections.get(layerId);
        return !!s && s.has(id);
    }, [selections]);

    const isHighlighted = useCallback<IsHighlighted>((layerId, id) => {
        if (isSelected(layerId, id)) return true;
        const h = highlights.get(layerId);
        return !!h && h.has(id);
    }, [highlights, isSelected]);

    // HOVER: replace highlight set for a layer
    const setHighlightForLayer = useCallback((layerId: string, ids: Iterable<string>) => {
        setHighlights(prev => {
            const next = new Map(prev);
            next.set(layerId, new Set(ids));
            return next;
        });
    }, []);

    // CLICK: toggle selection membership for the given ids
    const updateSelectionForLayer = useCallback(
        (layerId: string, ids: Iterable<string>, mode: SelectionUpdateMode = 'toggle') => {
            setSelections(prev => {
                const next = new Map(prev);
                const current = new Set(next.get(layerId) ?? []);
                for (const id of ids) {
                    if (mode === 'append') {
                        current.add(id);
                    } else if (mode === 'remove') {
                        current.delete(id);
                    } else {
                        current.has(id) ? current.delete(id) : current.add(id);
                    }
                }
                if (current.size) next.set(layerId, current);
                else next.delete(layerId);
                return next;
            });
        },
        []
    );

    const clearHighlighting = useCallback(
        () => {
            setHighlights(new Map())
        }, []);

    const clearSelection = useCallback(
        () => {
            setSelections(new Map())
        }, []);


    // updateTriggers should fire when either highlights OR selections change
    const triggerKeyFor = useCallback((layerId: string): string => {
        const h = highlights.get(layerId);
        const s = selections.get(layerId);
        if (!h && !s) return '';
        if (h && s) {
            const merged = new Set<string>(h);
            s.forEach(v => merged.add(v));
            return keyFromSet(merged);
        }
        return keyFromSet(h ?? s);
    }, [highlights, selections]);

    return <LinkedInteractionContext.Provider value={{
        highlights,
        isHighlighted,
        setHighlightForLayer,
        updateSelectionForLayer,
        clearHighlighting,
        clearSelection,
        triggerKeyFor
    }}>
        {children}
    </LinkedInteractionContext.Provider>;
};

export const useLinkedInteractionContext = () => {
    const context = React.useContext(LinkedInteractionContext);
    if (!context) {
        throw new Error("useLinkedInteractionContext must be used within a LinkedInteractionProvider");
    }
    return context;
};
