import React from "react";
import {MapTooltipType} from "../../old-interaction-context/interaction-types.ts";

interface BasicMapTooltipProps {
    tooltipInfo: MapTooltipType | null,

}

const BasicMapTooltip: React.FC<BasicMapTooltipProps> = ({tooltipInfo}) => {


    return (
        <>
            {tooltipInfo && tooltipInfo.lines && tooltipInfo.lines.length >= 1 && (
                <div
                    style={{
                        position: 'absolute',
                        zIndex: 1000,
                        pointerEvents: 'none',
                        left: tooltipInfo.x,
                        top: tooltipInfo.y,
                        background: 'rgba(0,0,0,0.85)',
                        color: '#fff',
                        padding: '6px 10px',
                        fontSize: '12px',
                        borderRadius: '4px',
                        whiteSpace: 'normal',
                        maxWidth: '300px'
                    }}
                >
                    {tooltipInfo.title && (
                        <div style={{fontWeight: 'bold', marginBottom: '4px'}}>
                            {tooltipInfo.title}:
                        </div>
                    )}
                    {tooltipInfo.lines?.map(({label, value}, i) => (
                        <div key={i} style={{
                            display: 'grid',
                            gridTemplateColumns: '1fr auto', // left: flexible, right: fits content
                            gap: '8px',
                            alignItems: 'start',
                            marginBottom: '4px',
                        }}>
                            <span
                                style={{
                                    textAlign: 'left',
                                    overflowWrap: 'break-word'
                                }}
                            >{label}</span>
                            <span
                                style={{
                                    textAlign: 'right',
                                    whiteSpace: 'nowrap',
                                    overflow: 'hidden',
                                    textOverflow: 'ellipsis',
                                    maxWidth: '160px',
                                }}
                                title={value} // hover shows full list
                            >
                            {value}
                            </span>
                        </div>
                    ))}
                </div>
            )}
        </>
    );
};
export default BasicMapTooltip;