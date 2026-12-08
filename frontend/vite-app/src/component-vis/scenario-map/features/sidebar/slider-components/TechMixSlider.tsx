import {ConfigProvider, Slider} from 'antd';
import homeHeatingIconUrl from "../../../../../assets/map-icons/home-heating-icon.svg";
import flashThunderIconUrl from "../../../../../assets/map-icons/thunder-bolt-icon.svg";

interface TechMixSliderProps {
    hpSharePercent: number;
    onChange: (hpShareFraction: number) => void;
}


// Shared HP/DH tech-mix slider row (icon + percentage flanking both ends) — used both for the
// global slider (IndividualScenarioEditor.tsx) and the per-cluster one (ClusterScenarioEditor.tsx),
// so both stay visually and behaviorally identical.
const TechMixSlider = ({hpSharePercent, onChange}: TechMixSliderProps) => {
    return (
        // percentages shown permanently at each end instead of a hover tooltip (which also had a
        // z-index conflict with the sidebar)
        <div style={{display: 'flex', alignItems: 'center', gap: 8}}>
            <span style={{
                display: 'flex',
                alignItems: 'center',
                gap: 4,
                fontSize: 12,
                color: '#fff',
                whiteSpace: 'nowrap'
            }}>
                <img src={flashThunderIconUrl} alt="" style={{width: 20, height: 20}}/>
                <span style={{
                    display: 'inline-block',
                    width: '4ch',                   // room for "100%"
                    fontVariantNumeric: 'tabular-nums', // all digits same width
                    textAlign: 'left'
                }}>
                    {hpSharePercent}%
                </span>
            </span>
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
                    <Slider
                        min={0}
                        max={100}
                        value={hpSharePercent}
                        onChange={(value) => onChange(value / 100)}
                        tooltip={{open: false}}
                        style={{
                            flex: 1,
                            marginLeft: 0,
                            marginRight: 0,
                        }}
                        styles={{
                            track: {backgroundColor: '#D4AC00'},
                            rail: {backgroundColor: '#C0392B'},
                            handle: {borderColor: '#D4AC00'}
                        }}
                    />
                </ConfigProvider>
            </div>
            <span style={{
                display: 'flex',
                alignItems: 'center',
                gap: 4,
                fontSize: 12,
                color: '#fff',
                whiteSpace: 'nowrap'
            }}>
                <span style={{
                    display: 'inline-block',
                    width: '4ch',                   // room for "100%"
                    fontVariantNumeric: 'tabular-nums', // all digits same width
                    textAlign: 'right'
                }}>
                    {100 - hpSharePercent}%
                </span>
                <img src={homeHeatingIconUrl} alt="" style={{width: 24, height: 24}}/>
            </span>
        </div>
    );
};
export default TechMixSlider;
