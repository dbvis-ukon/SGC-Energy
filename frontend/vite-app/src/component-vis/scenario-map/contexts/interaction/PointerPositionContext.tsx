import React, {useCallback, useEffect, useMemo, useRef} from 'react';

export type PointerPosition = { x: number; y: number };

type Listener = (p: PointerPosition) => void;

interface PointerPositionContextProps {
    /** Current position, read-only. Safe to read in event handlers and effects, not during render. */
    positionRef: React.RefObject<PointerPosition>;
    /** Called on every coalesced move. Returns an unsubscribe fn. */
    subscribe: (listener: Listener) => () => void;
    /** Feed from a pointermove handler on the map container. */
    trackPointer: (e: { clientX: number; clientY: number }) => void;
}

const PointerPositionContext = React.createContext<PointerPositionContextProps | undefined>(undefined);

export const usePointerPositionContext = () => {
    const context = React.useContext(PointerPositionContext);
    if (!context) throw new Error('usePointerPositionContext must be used within a PointerPositionProvider');
    return context;
};

export const PointerPositionProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {
    const positionRef = useRef<PointerPosition>({x: 0, y: 0});
    const listeners = useRef(new Set<Listener>());
    const frame = useRef<number | null>(null);

    const flush = useCallback(() => {
        frame.current = null;
        const p = positionRef.current;
        listeners.current.forEach(l => l(p));
    }, []);

    const trackPointer = useCallback((e: { clientX: number; clientY: number }) => {
        positionRef.current = {x: e.clientX, y: e.clientY};
        // Coalesce: pointermove can fire several times per frame on high-Hz mice.
        if (frame.current === null) frame.current = requestAnimationFrame(flush);
    }, [flush]);

    const subscribe = useCallback((listener: Listener) => {
        listeners.current.add(listener);
        return () => {
            listeners.current.delete(listener);
        };
    }, []);

    useEffect(() => () => {
        if (frame.current !== null) cancelAnimationFrame(frame.current);
    }, []);

    // Stable forever — no consumer ever re-renders because of this provider.
    const value = useMemo(
        () => ({positionRef, subscribe, trackPointer}),
        [subscribe, trackPointer],
    );

    return (
        <PointerPositionContext.Provider value={value}>
            {children}
        </PointerPositionContext.Provider>
    );
};

/**
 * Writes the position straight to a DOM node, bypassing React entirely.
 * Use this for the tooltip: zero renders while the pointer moves.
 */
export const useFollowPointer = (
    ref: React.RefObject<HTMLElement | null>,
    offset: PointerPosition = {x: 12, y: 12},
) => {
    const {subscribe, positionRef} = usePointerPositionContext();

    useEffect(() => {
        const apply = (p: PointerPosition) => {
            const el = ref.current;
            if (el) el.style.transform = `translate3d(${p.x + offset.x}px, ${p.y + offset.y}px, 0)`;
        };
        apply(positionRef.current); // position before the first move, avoids a corner flash
        return subscribe(apply);
    }, [ref, subscribe, positionRef, offset.x, offset.y]);
};