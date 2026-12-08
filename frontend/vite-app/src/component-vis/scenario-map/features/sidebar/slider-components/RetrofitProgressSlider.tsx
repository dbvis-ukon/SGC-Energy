import {ConfigProvider, Slider} from 'antd';
import type {ComponentProps, FC} from 'react';
import {useTranslationContext} from "../../../../../translation-handler/translation-context.tsx";
import {RETROFIT_PROGRESS_GRADIENT_CSS} from "../../../../helper/display-helper.ts";


// antd 6 dropped allowCross from its Slider types but still forwards unknown props to
// @rc-component/slider, which honours it (defaults to true). Re-adding it here keeps the
// call site type-checked; setting it false clamps a dragged handle to its neighbour, so
// the two handles stick instead of swapping roles.
type RangeSliderProps = ComponentProps<typeof Slider> & { allowCross?: boolean };
const RangeSlider = Slider as unknown as FC<RangeSliderProps>;

interface RetrofitProgressSliderProps {
    lbPercent: number;
    ubPercent: number;
    onChange: (lbFraction: number, ubFraction: number) => void;
}

// Shared retrofit-progress range slider (lower bound = already renovated, upper bound = ceiling
// the optimizer may not exceed) — used both for the global slider (IndividualScenarioEditor.tsx)
// and the per-cluster one (ClusterScenarioEditor.tsx), so both stay visually/behaviorally identical.
const RetrofitProgressSlider = ({lbPercent, ubPercent, onChange}: RetrofitProgressSliderProps) => {
    const {t, tl} = useTranslationContext();

    return (
        <>
            {/* left handle = already renovated (fixed baseline, informational),
                right handle = renovation ceiling the optimizer may not exceed —
                a single range slider self-explains via its two labeled ends;
                dragging both handles together expresses a fixed retrofit degree,
                so no separate x_retro_fix mode is needed here */}
            <div style={{display: 'flex', justifyContent: 'space-between', margin: "5px 10px"}}>
                <span style={{fontSize: 11, color: '#999'}}>
                    {t(tl.scenario.custom_retrofit_lb_label)}
                </span>
                <span style={{fontSize: 11, color: '#999'}}>
                    {t(tl.scenario.custom_retrofit_ub_label)}
                </span>
            </div>
            <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                fontSize: 12,
                color: '#fff',
            }}>
                <span style={{width: "20px"}}></span>
                <span style={{
                    display: 'inline-block',
                    width: '4ch',                   // room for "100%"
                    fontVariantNumeric: 'tabular-nums', // all digits same width
                    textAlign: 'left'
                }}>
                    {lbPercent}%
                </span>
                {/* same color scale as the Sanierungsstand map view (getEnergyDemandColor) —
                    the rail shows the full gradient across its whole width regardless of handle
                    position, and the track (between the handles) is left transparent so the
                    gradient isn't hidden underneath it. The two zones outside [lb, ub] (not part
                    of the chosen range) are grayed out via overlay bars on top of the rail. */}
                <div style={{position: 'relative', flex: 1, display: 'flex', alignItems: 'center', margin: "0px 2px"}}>
                    <ConfigProvider
                        theme={{
                            components: {
                                Slider: {
                                    railSize: 10,          // thickness of rail + track (default 4)
                                    handleSize: 10,       // handle diameter (default 10)
                                    handleSizeHover: 12,  // handle diameter on hover (default 12)
                                    controlSize: 14,      // overall slider height; keep >= railSize and handleSizeHover
                                    handleLineWidth: 2,   // handle border width
                                    handleLineWidthHover: 3,
                                },
                            },
                        }}
                    >
                        <RangeSlider
                            range
                            allowCross={false}
                            min={0}
                            max={100}
                            value={[lbPercent, ubPercent]}
                            onChange={(value) => {
                                const [lb, ub] = value as number[];
                                onChange(lb / 100, ub / 100);
                            }}
                            tooltip={{open: false}}
                            style={{flex: 1, margin: 0}}
                            styles={{
                                rail: {background: RETROFIT_PROGRESS_GRADIENT_CSS},
                                track: {backgroundColor: 'transparent'},
                                handle: {borderColor: '#fff', zIndex: 2},
                            }}
                        />
                    </ConfigProvider>
                    {/* explicit zIndex below the handle's (2 via handleStyle above) — without it,
                        these overlays (positioned siblings appended after the Slider in the DOM)
                        paint on top of everything inside it, including the drag handles */}
                    <div style={{
                        position: 'absolute', left: 0, top: '50%', transform: 'translateY(-50%)',
                        height: 10, width: `${lbPercent}%`, background: 'rgba(0,0,0,0.55)',
                        pointerEvents: 'none', borderRadius: 2, zIndex: 1,
                    }}/>
                    <div style={{
                        position: 'absolute', right: 0, top: '50%', transform: 'translateY(-50%)',
                        height: 10, width: `${100 - ubPercent}%`, background: 'rgba(0,0,0,0.55)',
                        pointerEvents: 'none', borderRadius: 2, zIndex: 1,
                    }}/>
                </div>
                <span style={{
                    display: 'inline-block',
                    width: '4ch',                   // room for "100%"
                    fontVariantNumeric: 'tabular-nums', // all digits same width
                    textAlign: 'right'
                }}>
                    {ubPercent}%
                </span>
                <span style={{width: "20px"}}></span>
            </div>
        </>
    );
};
export default RetrofitProgressSlider;
