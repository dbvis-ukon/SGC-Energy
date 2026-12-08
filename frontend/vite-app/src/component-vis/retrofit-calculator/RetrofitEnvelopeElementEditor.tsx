import React from "react";
import {Button, InputNumber, Select, Slider, Space, Tag, Typography} from "antd";
import {
    AppliedInsulation,
    BaseEnvelopeElementResponse,
    BaseEnvelopeResponse,
    MeasureSpec,
    MeasureTypeResponse,
    RetrofitEnvelopeElementRequest,
} from "../../api-handler/optimization-data-types.ts";
import {useTranslationContext} from "../../translation-handler/translation-context.tsx";
import {TranslationPath} from "../../translation-handler/translations.ts";
import RetrofitMeasureStatus, {MeasureStatus} from "./RetrofitMeasureStatus.tsx";

const OPENINGS = new Set<keyof BaseEnvelopeResponse>(["window", "roof_window", "door"]);
const D_MAX_FALLBACK = 0.40;
const D_DEFAULT = 0.10;

interface RetrofitEnvelopeElementEditorProps {
    element: keyof BaseEnvelopeResponse;
    houseElem: BaseEnvelopeElementResponse;
    measureElem: RetrofitEnvelopeElementRequest;
    catalogEntry: Partial<Record<MeasureSpec, MeasureTypeResponse>>;
    allowedSpecs?: MeasureSpec[] | null;
    usualInsulation?: AppliedInsulation;
    advancedInsulation?: AppliedInsulation;
    usualSpec?: MeasureSpec | null;
    status: MeasureStatus;
    handleCustomHouseChange: (path: string, value: unknown) => void;
    handleCustomMeasureChange: (path: string, value: unknown) => void;
}

// Editor for one envelope element: area, retrofit status and measure.
const RetrofitEnvelopeElementEditor: React.FC<RetrofitEnvelopeElementEditorProps> = (
    {
        element, houseElem, measureElem, catalogEntry, allowedSpecs, usualInsulation, advancedInsulation, usualSpec, status,
        handleCustomHouseChange, handleCustomMeasureChange
    }
) => {
    const {t, tl, numberFormatHelper, numberParseHelper} = useTranslationContext();

    const isOpening = OPENINGS.has(element);
    const specOptions = (allowedSpecs ?? Object.keys(catalogEntry) as MeasureSpec[])
        .filter(spec => catalogEntry[spec] != undefined);
    const current = measureElem.insulation[0];
    const currentType = current ? catalogEntry[current.spec] : undefined;
    const openingType = isOpening && measureElem.spec ? catalogEntry[measureElem.spec] : undefined;
    const hasExisting = houseElem.d_existing > 0;
    // replace also strips non-insulation layers, so it is tagged without existing insulation too
    const rs = tl.retroFitSelector;
    const existingTag = currentType?.replace
        ? (hasExisting ? rs.replaces_existing_insulation : rs.replaces_existing)
        : hasExisting ? rs.adds_to_existing : undefined;

    const capD = (spec: MeasureSpec, d: number) => Math.min(d, catalogEntry[spec]?.d_max ?? D_MAX_FALLBACK);

    const setInsulation = (insulation: AppliedInsulation) => {
        handleCustomMeasureChange(`envl.${element}.insulation`, [insulation, ...measureElem.insulation.slice(1)]);
    };

    const handleSpecChange = (spec: MeasureSpec) => {
        setInsulation({spec, d: capD(spec, current?.d ?? usualInsulation?.d ?? D_DEFAULT)});
    };

    const presets = [
        {key: "usual", label: t(tl.retroFitSelector.preset_usual), insulation: usualInsulation},
        {key: "advanced", label: t(tl.retroFitSelector.preset_advanced), insulation: advancedInsulation},
    ].filter((p): p is { key: string, label: string, insulation: AppliedInsulation } =>
        p.insulation != undefined && specOptions.includes(p.insulation.spec));

    const applyPreset = (preset: AppliedInsulation) => {
        setInsulation({spec: preset.spec, d: capD(preset.spec, preset.d)});
    };

    const isActivePreset = (preset: AppliedInsulation) =>
        current?.spec === preset.spec && Math.round(current.d * 100) === Math.round(preset.d * 100);

    const sliderMarks = Object.fromEntries(presets
        .filter(p => p.insulation.spec === current?.spec)
        .map(p => [Math.round(capD(p.insulation.spec, p.insulation.d) * 100), ""]));

    const handleStatusChange = (next: MeasureStatus) => {
        handleCustomMeasureChange(`pre_applied.envl.${element}`, next === "pre");
        handleCustomMeasureChange(`to_apply.envl.${element}`, next === "planned");
        if (next === "none" || specOptions.length === 0) return;
        if (isOpening) {
            if (!measureElem.spec) {
                const spec = usualSpec && specOptions.includes(usualSpec) ? usualSpec : specOptions[0];
                handleCustomMeasureChange(`envl.${element}.spec`, spec);
            }
            return;
        }
        if (current) return;
        const fallback = usualInsulation && specOptions.includes(usualInsulation.spec)
            ? usualInsulation
            : {spec: specOptions[0], d: D_DEFAULT};
        setInsulation({spec: fallback.spec, d: capD(fallback.spec, fallback.d)});
    };

    return (
        <>
            <div className="field-group">
                <label>{t(tl.retroFitSelector.area_full)}</label>
                <Space.Compact style={{width: "100%"}}>
                    <InputNumber
                        value={houseElem.A.total}
                        style={{width: "100%"}}
                        min={0}
                        formatter={(value) => numberFormatHelper(value)}
                        parser={(value) => numberParseHelper(value)}
                        onChange={(value) => handleCustomHouseChange(`envl.${element}.A.total`, value)}
                    />
                    <Space.Addon>{t(tl.units.sqm)}</Space.Addon>
                </Space.Compact>
                {hasExisting && (
                    <Typography.Text type="secondary" style={{fontSize: "0.75rem"}}>
                        {t(tl.retroFitSelector.d_existing)}: {numberFormatHelper(houseElem.d_existing * 100, 0)} {t(tl.units.cm)}
                    </Typography.Text>
                )}
            </div>
            <RetrofitMeasureStatus value={status} onChange={handleStatusChange}/>
            {status !== "none" && isOpening && specOptions.length > 0 && (
                <div className="field-group">
                    <label>{t(tl.retroFitSelector.insulation_spec)}</label>
                    <Select<MeasureSpec>
                        value={measureElem.spec ?? undefined}
                        options={specOptions.map(spec => ({
                            value: spec,
                            label: t(`measureSpecs.${spec}` as TranslationPath),
                        }))}
                        style={{width: "100%"}}
                        popupMatchSelectWidth={false}
                        onChange={(spec) => handleCustomMeasureChange(`envl.${element}.spec`, spec)}
                    />
                    {openingType?.U != null && (
                        <Typography.Text type="secondary" style={{fontSize: "0.75rem"}}>
                            U {numberFormatHelper(openingType.U, 2)} {t(tl.units.w_sqm_k)}
                            {openingType.g != null && <>{" · "}g {numberFormatHelper(openingType.g, 2)}</>}
                        </Typography.Text>
                    )}
                </div>
            )}
            {status !== "none" && !isOpening && presets.length > 0 && (
                <div className="field-group">
                    <Space.Compact block>
                        {presets.map(p => (
                            <Button
                                key={p.key}
                                size="small"
                                type={isActivePreset(p.insulation) ? "primary" : "default"}
                                onClick={() => applyPreset(p.insulation)}
                                style={{flex: 1}}
                            >
                                {p.label}
                            </Button>
                        ))}
                    </Space.Compact>
                </div>
            )}
            {status !== "none" && !isOpening && specOptions.length > 0 && (
                <div className="field-group">
                    <label>{t(tl.retroFitSelector.insulation_spec)}</label>
                    <Select<MeasureSpec>
                        value={current?.spec}
                        options={specOptions.map(spec => ({
                            value: spec,
                            label: t(`measureSpecs.${spec}` as TranslationPath),
                        }))}
                        style={{width: "100%"}}
                        popupMatchSelectWidth={false}
                        onChange={handleSpecChange}
                    />
                    {currentType && (
                        <Typography.Text type="secondary" style={{fontSize: "0.75rem"}}>
                            λ {currentType.layers.map(l => numberFormatHelper(l.lam, 3)).join(" / ")} {t(tl.units.w_m_k)}
                            {" · "}{t(tl.retroFitSelector.d_max)} {numberFormatHelper((currentType.d_max ?? D_MAX_FALLBACK) * 100, 0)} {t(tl.units.cm)}
                            {existingTag && (
                                <Tag style={{marginLeft: 6, fontSize: "0.7rem"}}>
                                    {t(existingTag)}
                                </Tag>
                            )}
                        </Typography.Text>
                    )}
                </div>
            )}
            {status !== "none" && !isOpening && current && (
                <div className="field-group">
                    <label>
                        {t(tl.retroFitSelector.insulation_thickness)}: {numberFormatHelper(current.d * 100, 0)} {t(tl.units.cm)}
                    </label>
                    <Slider
                        min={1}
                        max={Math.round((currentType?.d_max ?? D_MAX_FALLBACK) * 100)}
                        step={1}
                        marks={sliderMarks}
                        value={Math.round(current.d * 100)}
                        tooltip={{formatter: (v) => `${v} ${t(tl.units.cm)}`}}
                        onChange={(v: number) => setInsulation({spec: current.spec, d: v / 100})}
                    />
                </div>
            )}
        </>
    );
};

export default RetrofitEnvelopeElementEditor;
