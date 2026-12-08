import React, {useLayoutEffect, useState} from "react";
import {Button, Collapse} from "antd";
import {CloseOutlined, EditOutlined, RightOutlined, ToolOutlined} from "@ant-design/icons";
import {useTranslationContext} from "../../../../translation-handler/translation-context.tsx";
import {BaseDisplayText, TooltipContent} from "../../contexts/interaction/interaction-types.ts";

interface MapPopupProps {
    ref: React.Ref<HTMLDivElement>;
    content?: TooltipContent;
    // building popup, retrofit view only: one row (name + % applied) per applied measure
    measureProgress?: BaseDisplayText[];
    // retrofit view only: one collapsible section per applied measure
    measures?: TooltipContent[];
    // edge popup only: skip the outer "Einzelmaßnahmen" group wrapper and render the
    // per-item collapse directly, since there's only ever one group of items here
    flattenMeasures?: boolean;
    // node popup only, "Individuell" scenario only: renders in the exact same label/value row
    // style as the plain lines below, but with a clickable Ja/Nein value instead of static text
    // (e.g. toggling district heating injection on/off) — kept as a single generic, purpose-
    // agnostic prop rather than extending TooltipContent itself, since TooltipContent is also
    // used for the plain, non-interactive hover tooltip (MapTooltip.tsx)
    toggleRow?: {
        label: string;
        allowed: boolean;
        onToggle: () => void;
    };
    // building popup only: opens this building preselected/calculated in the retrofit calculator
    onOpenRetrofitCalculator?: () => void;
    onClose: () => void;
}

// Position and visibility of the wrapper div are set imperatively by BaseDeckGLMap.tsx
// (style.transform/visibility, updated on every pan/zoom) rather than through React state —
// this JSX never sets those two properties itself, so React's re-renders (e.g. when `content`
// changes) never fight the imperative positioning in between two pan/zoom ticks.
const MapPopup: React.FC<MapPopupProps> = ({
                                               ref,
                                               content,
                                               measureProgress,
                                               measures,
                                               flattenMeasures,
                                               toggleRow,
                                               onOpenRetrofitCalculator,
                                               onClose
                                           }) => {

    const {t, tl} = useTranslationContext()
    const [retrofitBtnHovered, setRetrofitBtnHovered] = useState(false);

    const expandIcon = ({isActive}: { isActive?: boolean }) => (
        <RightOutlined rotate={isActive ? 90 : 0} style={{color: '#fff'}}/>
    );

    useLayoutEffect(() => {
        if (ref && typeof ref === 'object' && ref.current) {
            ref.current.style.visibility = 'hidden';
        }
    }, [ref]);

    return (
        <div
            ref={ref}
            style={{
                position: 'absolute',
                zIndex: 2500, // below the hover tooltip (MapTooltip.tsx uses 3000)
                left: 0,
                top: 0,
                // this outer div's own layout box stays at its untransformed position/size (CSS
                // transforms on the inner content div don't affect the parent's box) — if this
                // one were pointer-auto, it'd leave a click-blocking "ghost" area below the
                // popup, since the content is shifted up by -50% via its own transform below
                pointerEvents: 'none',
            }}
        >
            {content && (
                <div
                    style={{
                        position: 'relative',
                        transform: 'translate(14px, -50%)', // offset from the anchor, vertically centered on it
                        background: 'rgba(0,0,0,0.85)',
                        color: '#fff',
                        padding: '8px 12px',
                        fontSize: '12px',
                        borderRadius: '4px',
                        borderLeft: '3px solid #fff', // small visual anchor pointing back at the building
                        minWidth: '160px',
                        maxWidth: '280px',
                        maxHeight: '50vh', // caps popup height relative to the viewport once measures are expanded
                        overflowY: 'auto',
                        pointerEvents: 'auto', // only the actually-visible, correctly-transformed box is clickable
                    }}
                >
                    <div style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'flex-start',
                        gap: '8px'
                    }}>
                        <div style={{fontWeight: 'bold', overflowWrap: 'break-word'}}>{content.title}</div>
                        <CloseOutlined onClick={onClose}
                                       style={{cursor: 'pointer', color: '#ccc', marginTop: 2, flexShrink: 0}}/>
                    </div>
                    {toggleRow && (
                        <div style={{
                            display: 'grid',
                            gridTemplateColumns: '1fr auto',
                            gap: '8px',
                            marginTop: '4px',
                        }}>
                            <span style={{color: '#ccc'}}>{toggleRow.label}</span>
                            <span
                                onClick={toggleRow.onToggle}
                                style={{
                                    color: '#fff',
                                    cursor: 'pointer',
                                    textDecoration: 'underline',
                                    textUnderlineOffset: '2px',
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '4px',
                                }}
                            >
                                <EditOutlined style={{fontSize: '11px', color: '#ccc'}}/>
                                {toggleRow.allowed ? t(tl.scenario.bool_yes) : t(tl.scenario.bool_no)}
                            </span>
                        </div>
                    )}
                    {content.lines?.map(({label, value}, i) => (
                        <div key={i} style={{
                            display: 'grid',
                            gridTemplateColumns: '1fr auto',
                            gap: '8px',
                            marginTop: '4px',
                        }}>
                            <span style={{color: '#ccc'}}>{label}</span>
                            <span style={{color: '#fff'}}>{value}</span>
                        </div>
                    ))}
                    {measureProgress && measureProgress.length > 0 && (
                        <>
                            <div style={{marginTop: '8px', fontWeight: 'bold'}}>
                                {t(tl.scenario.tooltip_measures_group)}
                            </div>
                            {measureProgress.map(({label, value}, i) => (
                                <div key={i} style={{
                                    display: 'grid',
                                    gridTemplateColumns: '1fr auto',
                                    gap: '8px',
                                    marginTop: '4px',
                                }}>
                                    <span style={{color: '#ccc'}}>{label}</span>
                                    <span style={{color: '#fff'}}>{value}</span>
                                </div>
                            ))}
                        </>
                    )}
                    {measures && measures.length > 0 && (
                        flattenMeasures ? (
                            <Collapse
                                ghost
                                size="small"
                                style={{marginTop: '4px', fontSize: '12px'}}
                                expandIcon={expandIcon}
                                items={measures.map((measure, i) => ({
                                    key: i,
                                    label: <span style={{color: '#fff', fontSize: '12px'}}>{measure.title}</span>,
                                    children: measure.lines?.map(({label, value}, j) => (
                                        <div key={j} style={{
                                            display: 'grid',
                                            gridTemplateColumns: '1fr auto',
                                            gap: '8px',
                                            marginTop: '4px',
                                        }}>
                                            <span style={{color: '#ccc', fontSize: '12px'}}>{label}</span>
                                            <span style={{color: '#fff', fontSize: '12px'}}>{value}</span>
                                        </div>
                                    )),
                                }))}
                            />
                        ) : (
                            <Collapse
                                ghost
                                size="small"
                                style={{marginTop: '4px', fontSize: '12px'}}
                                expandIcon={expandIcon}
                                defaultActiveKey={[]}
                                items={[{
                                    key: 'measures',
                                    label: <span style={{
                                        color: '#fff',
                                        fontSize: '12px'
                                    }}>{t(tl.scenario.tooltip_measures_group)}</span>,
                                    children: (
                                        <Collapse
                                            ghost
                                            size="small"
                                            style={{fontSize: '12px'}}
                                            expandIcon={expandIcon}
                                            items={measures.map((measure, i) => ({
                                                key: i,
                                                label: <span
                                                    style={{color: '#fff', fontSize: '12px'}}>{measure.title}</span>,
                                                children: measure.lines?.map(({label, value}, j) => (
                                                    <div key={j} style={{
                                                        display: 'grid',
                                                        gridTemplateColumns: '1fr auto',
                                                        gap: '8px',
                                                        marginTop: '4px',
                                                    }}>
                                                        <span style={{color: '#ccc', fontSize: '12px'}}>{label}</span>
                                                        <span style={{color: '#fff', fontSize: '12px'}}>{value}</span>
                                                    </div>
                                                )),
                                            }))}
                                        />
                                    ),
                                }]}
                            />
                        )
                    )}
                    {onOpenRetrofitCalculator && (
                        <Button
                            type="text"
                            icon={<ToolOutlined/>}
                            onClick={onOpenRetrofitCalculator}
                            onMouseEnter={() => setRetrofitBtnHovered(true)}
                            onMouseLeave={() => setRetrofitBtnHovered(false)}
                            block
                            style={{
                                marginTop: '8px',
                                borderTop: '1px solid rgba(255,255,255,0.2)',
                                borderRadius: 0,
                                paddingTop: '8px',
                                height: 'auto',
                                color: '#fff',
                                backgroundColor: retrofitBtnHovered ? 'rgba(255,255,255,0.15)' : 'transparent',
                                transition: 'background-color 0.15s',
                            }}
                        >
                            {t(tl.scenario.tooltip_open_retrofit_calculator)}
                        </Button>
                    )}
                </div>
            )}
        </div>
    );
};

export default MapPopup;
