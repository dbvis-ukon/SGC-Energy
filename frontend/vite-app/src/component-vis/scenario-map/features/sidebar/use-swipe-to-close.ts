import React, {useCallback, useRef} from "react";


// a swipe has to be clearly sideways before we take it, otherwise it stays a vertical scroll
const LOCK_DISTANCE = 12;          // px moved before the direction is decided
const HORIZONTAL_RATIO = 1.5;      // |dx| must exceed |dy| by this much
const CLOSE_DISTANCE = 80;         // px towards the closing side that closes on release
// controls that own horizontal drags themselves
const IGNORE_SELECTOR = "input, textarea, [role='slider'], .ant-slider, .ant-select, .ant-segmented";

interface SwipeState {
    pointerId: number;
    startX: number;
    startY: number;
    dx: number;
    locked: "horizontal" | null;
    /** inline transition React set (width), restored after the drag */
    prevTransition: string;
}

/**
 * Touch swipe towards the screen edge the sidebar sits on closes it, it follows the finger meanwhile.
 * `direction` is the way the sidebar slides out: "right" for one docked right (scenario map), "left" for one docked left.
 * Touch only: a mouse drag in the sidebar is text selection. Pair with `touch-action: pan-y` on the element,
 * so the browser keeps vertical scrolling and hands horizontal moves to us.
 * No setPointerCapture needed: touch pointers are implicitly captured by the element they started on.
 */
export function useSwipeToClose(
    elementRef: React.RefObject<HTMLElement | null>,
    enabled: boolean,
    onClose: () => void,
    direction: "left" | "right" = "right",
) {
    const sign = direction === "right" ? 1 : -1;
    const swipe = useRef<SwipeState | null>(null);

    const reset = useCallback(() => {
        const el = elementRef.current;
        const s = swipe.current;
        if (el && s?.locked) {
            el.style.transform = "";
            el.style.transition = s.prevTransition;
        }
        swipe.current = null;
    }, [elementRef]);

    const onPointerDown = useCallback((e: React.PointerEvent) => {
        const el = elementRef.current;
        const target = e.target as Element;
        // events from portals (settings modal, select dropdowns) bubble through React, but aren't in the sidebar
        if (!enabled || e.pointerType !== "touch" || !el?.contains(target) || target.closest(IGNORE_SELECTOR)) return;
        swipe.current = {pointerId: e.pointerId, startX: e.clientX, startY: e.clientY, dx: 0, locked: null, prevTransition: ""};
    }, [enabled, elementRef]);

    const onPointerMove = useCallback((e: React.PointerEvent) => {
        const s = swipe.current;
        const el = elementRef.current;
        if (!s || !el || e.pointerId !== s.pointerId) return;
        const dx = e.clientX - s.startX;
        const dy = e.clientY - s.startY;

        if (!s.locked) {
            if (Math.abs(dx) < LOCK_DISTANCE && Math.abs(dy) < LOCK_DISTANCE) return;
            if (sign * dx > 0 && Math.abs(dx) > HORIZONTAL_RATIO * Math.abs(dy)) {
                s.locked = "horizontal";
                s.prevTransition = el.style.transition;
                el.style.transition = "none";
            } else {
                swipe.current = null; // vertical (scroll) or away from the edge: not ours
                return;
            }
        }
        s.dx = Math.max(0, sign * dx); // distance towards the edge
        el.style.transform = `translateX(${sign * s.dx}px)`;
    }, [elementRef, sign]);

    const onPointerUp = useCallback((e: React.PointerEvent) => {
        const s = swipe.current;
        if (!s || e.pointerId !== s.pointerId) return;
        const shouldClose = s.locked === "horizontal" && s.dx > CLOSE_DISTANCE;
        reset();
        if (shouldClose) onClose();
    }, [reset, onClose]);

    return {onPointerDown, onPointerMove, onPointerUp, onPointerCancel: reset};
}
