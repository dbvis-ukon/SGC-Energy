import React from "react";

import FlatIcon from '../../../../../assets/map-icons/building-flat.svg?react';
import PreviewIcon from '../../../../../assets/map-icons/building-preview.svg?react';
import ExtrudedIcon from '../../../../../assets/map-icons/building-extruded.svg?react';


export type Show3DIconState = 'flat' | 'preview' | 'extruded';

export interface Show3DIconProps {
    state: Show3DIconState;
    size?: number;
}

const LAYERS: ReadonlyArray<{
    state: Show3DIconState;
    Icon: React.FC<React.SVGProps<SVGSVGElement>>;
}> = [
    {state: 'flat', Icon: FlatIcon},
    {state: 'preview', Icon: PreviewIcon},
    {state: 'extruded', Icon: ExtrudedIcon},
];


/**
 * flat      → footprint only
 * preview   → footprint + dashed volume (hover: "this is what the toggle does")
 * extruded  → footprint + solid volume
 *
 * The upper structure exists twice, dashed and solid, so the states cross-fade
 * instead of popping. Inherits colour from the button via currentColor.
 */
export const Show3DIcon: React.FC<Show3DIconProps> = (
    {state, size = 24}) => (

    <span
        role="presentation"
        style={{
            position: 'relative',
            display: 'block',
            width: size,
            height: size,
            // the svgs draw with currentColor, inherited from MapControlButton
            lineHeight: 0,
        }}
    >
        {LAYERS.map(({state: layerState, Icon}) => (
            <span
                key={layerState}
                style={{
                    position: 'absolute',
                    inset: 0,
                    opacity: layerState === state ? 1 : 0,
                    transition: 'opacity 180ms ease-out',
                }}
            >
                <Icon width={size} height={size}/>
            </span>
        ))}
    </span>
);

export default Show3DIcon;
