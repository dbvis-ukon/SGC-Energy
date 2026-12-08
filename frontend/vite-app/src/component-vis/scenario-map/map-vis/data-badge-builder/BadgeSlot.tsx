import React, {useCallback} from "react";
import {BadgeAnchor} from "./badge-helper.ts";

interface BadgeSlotProps {
    anchor: BadgeAnchor;
    setNodeRef: (key: string, el: HTMLElement | null) => void;
    onEnter: (anchor: BadgeAnchor) => void;
    onLeave: (anchor: BadgeAnchor) => void;
    onClick: (anchor: BadgeAnchor) => void;
    children: React.ReactNode;
}

/**
 * Owns position and pointer routing for one badge. Positioned entirely by the overlay's transform writes
 * => never re-renders during panning!
 */
const BadgeSlotBase: React.FC<BadgeSlotProps> = (
    {
        anchor,
        setNodeRef,
        onEnter,
        onLeave,
        onClick,
        children
    }
) => {
    const ref = useCallback(
        (el: HTMLElement | null) => setNodeRef(anchor.key, el),
        [setNodeRef, anchor.key],
    );

    return (
        <div
            ref={ref}
            style={{
                position: 'absolute',
                top: 0,
                left: 0,
                willChange: 'transform, opacity',
                opacity: anchor.hidden ? 0 : 1,
                // faded-out badges must not swallow hover or clicks
                pointerEvents: anchor.hidden ? 'none' : 'auto',
                transition: `opacity ${anchor.hidden ? 100 : 300}ms ease`,
            }}
            onPointerEnter={() => onEnter(anchor)}
            onPointerLeave={() => onLeave(anchor)}
            onClick={() => onClick(anchor)}
        >
            {children}
        </div>
    );
};

export const BadgeSlot = React.memo(BadgeSlotBase);