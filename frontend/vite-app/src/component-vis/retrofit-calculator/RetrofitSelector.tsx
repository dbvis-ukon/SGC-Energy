import React, {useMemo} from "react";

import '../retrofit-calculator/retrofit.css';
import {InputHouseDataResponse, RetrofitCostsUserParameters, RetrofitDataResponse} from "../../api-handler/optimization-data-types.ts";
import {SelectOption} from "../../component-ui/ui-helper/types.ts";

import {
    Select,
    InputNumber,
    Space,
    Collapse,
    Checkbox,
    Segmented,
    Button,
    type CollapseProps,
    CheckboxChangeEvent
} from 'antd';
import {useTranslationContext} from "../../translation-handler-context/translation-context.tsx";
import {RightOutlined} from "@ant-design/icons";


const ENVELOPE_LOC_OPTIONS: Partial<Record<string, string[]>> = {
    roof:     ['ext', 'int'],
    ext_wall: ['ext', 'int'],
};

const ENVELOPE_SPEC_OPTIONS: Record<string, Record<string, string[]>> = {
    roof:        { ext: ['pitched', 'horizontal'], int: ['accessible', 'nonaccessible'] },
    floor:       { int: ['cellar', 'soil'] },
    window:      { ext: ['2WSV', 'PH'] },
    roof_window: { ext: ['SFH', 'MFH'] },
    door:        { ext: ['SFH', 'MFH'] },
};

const ENVELOPE_HAS_D = new Set(['roof', 'ext_wall', 'basem_wall', 'floor']);

interface RetrofitSelectorProps {
    houseLookup: Map<string, InputHouseDataResponse>,
    measuresLookup: Map<string, RetrofitDataResponse>,
    measuresLookupUsual: Map<string, RetrofitDataResponse>,
    selectedHouseOption: SelectOption,
    handleCustomHouseChange: (path: string, value: unknown) => void,
    handleCustomMeasureChange: (path: string, value: unknown) => void,
    costParams: RetrofitCostsUserParameters,
    defaultCostParams: RetrofitCostsUserParameters,
    handleCostParamChange: (key: keyof RetrofitCostsUserParameters, value: number) => void,
    handleResetCostParams: () => void,
    minWidth: number,
}

const RetrofitSelector: React.FC<RetrofitSelectorProps> = (
    {
        houseLookup,
        measuresLookup,
        measuresLookupUsual,
        selectedHouseOption,
        handleCustomHouseChange,
        handleCustomMeasureChange,
        costParams,
        defaultCostParams,
        handleCostParamChange,
        handleResetCostParams,
        minWidth
    }: RetrofitSelectorProps
) => {

    const { t, tl, numberFormatHelper } = useTranslationContext();

    const currHouseData: InputHouseDataResponse | undefined = useMemo(
        () => houseLookup.get(selectedHouseOption.value),
        [selectedHouseOption, houseLookup]
    );

    const currMeasuresData: RetrofitDataResponse | undefined = useMemo(
        () => measuresLookup.get(selectedHouseOption.value),
        [selectedHouseOption, measuresLookup]
    );

    const buildingTypeOptions: Record<string, SelectOption> = {
        "EFH": { label: t(tl.buildingType.SFH), value: "EFH" },
        "MFH": { label: t(tl.buildingType.MFH), value: "MFH" },
        "RH": { label: t(tl.buildingType.TH), value: "RH" },
        "HH": { label: t(tl.buildingType.AB), value: "HH" },
        "SFH": { label: t(tl.buildingType.SFH), value: "SFH" },
        "TH": { label: t(tl.buildingType.TH), value: "TH" },
        "AB": { label: t(tl.buildingType.AB), value: "AB" },
    }

    const ageClassOptions = useMemo<Record<string, SelectOption>>(() => ({
        "A": { label: t(tl.buildingAgeClass.A), value: "A" },
        "B": { label: t(tl.buildingAgeClass.B), value: "B" },
        "C": { label: t(tl.buildingAgeClass.C), value: "C" },
        "D": { label: t(tl.buildingAgeClass.D), value: "D" },
        "E": { label: t(tl.buildingAgeClass.E), value: "E" },
        "F": { label: t(tl.buildingAgeClass.F), value: "F" },
        "G": { label: t(tl.buildingAgeClass.G), value: "G" },
        "H": { label: t(tl.buildingAgeClass.H), value: "H" },
        "I": { label: t(tl.buildingAgeClass.I), value: "I" },
        "J": { label: t(tl.buildingAgeClass.J), value: "J" },
        "K": { label: t(tl.buildingAgeClass.K), value: "K" },
        "L": { label: t(tl.buildingAgeClass.L), value: "L" },
    }), [t, tl]);



    const locLabels = useMemo<Record<string, string>>(() => ({
        ext: t(tl.measureLabels.loc_ext),
        int: t(tl.measureLabels.loc_int),
    }), [t, tl]);

    const specLabels = useMemo<Record<string, string>>(() => ({
        pitched:       t(tl.measureLabels.spec_pitched),
        horizontal:    t(tl.measureLabels.spec_horizontal),
        accessible:    t(tl.measureLabels.spec_accessible),
        nonaccessible: t(tl.measureLabels.spec_nonaccessible),
        cellar:        t(tl.measureLabels.spec_cellar),
        soil:          t(tl.measureLabels.spec_soil),
        '2WSV':        t(tl.measureLabels.spec_2WSV),
        PH:            t(tl.measureLabels.spec_PH),
        SFH:           t(tl.measureLabels.spec_SFH),
        MFH:           t(tl.measureLabels.spec_MFH),
    }), [t, tl]);

    const renderEnvelopeRetrofitFields = (element: string): React.ReactNode => {
        if (!currMeasuresData) return null;
        const elemData = currMeasuresData.envl[element as keyof RetrofitDataResponse['envl']];
        const locOptions = ENVELOPE_LOC_OPTIONS[element];
        const currentLoc = elemData.loc_ins;
        const specOptions = ENVELOPE_SPEC_OPTIONS[element]?.[currentLoc] ?? null;

        const origId = String(currMeasuresData.id);
        const usualElem = measuresLookupUsual.get(origId)?.envl[element as keyof RetrofitDataResponse['envl']];
        const advancedElem = measuresLookup.get(origId)?.envl[element as keyof RetrofitDataResponse['envl']];

        const applyDPreset = (usual: boolean) => {
            const src = usual ? usualElem : advancedElem;
            if (!src) return;
            handleCustomMeasureChange(`envl.${element}.d`, src.d);
            handleCustomMeasureChange(`envl.${element}.U`, src.U);
        };

        const selectedDPreset: string | undefined =
            elemData.d === usualElem?.d ? "usual" :
            elemData.d === advancedElem?.d ? "advanced" :
            undefined;

        return (
            <>
                {ENVELOPE_HAS_D.has(element) && usualElem && advancedElem && (
                    <div className="field-group">
                        <label>{t(tl.retroFitSelector.insulation_thickness)}</label>
                        <Segmented
                            value={selectedDPreset}
                            options={[
                                { value: "usual",    label: `${Math.round((usualElem.d ?? 0) * 100)} cm` },
                                { value: "advanced", label: `${Math.round((advancedElem.d ?? 0) * 100)} cm` },
                            ]}
                            onChange={(v) => applyDPreset(v === "usual")}
                            block
                            size="small"
                        />
                    </div>
                )}
                {locOptions && locOptions.length > 1 && (
                    <div className="field-group">
                        <label>{t(tl.retroFitSelector.insulation_placement)}</label>
                        <Select
                            value={{ value: currentLoc, label: locLabels[currentLoc] }}
                            options={locOptions.map(loc => ({ value: loc, label: locLabels[loc] }))}
                            style={{ width: "100%" }}
                            popupMatchSelectWidth={false}
                            onChange={(_, option) => {
                                const newLoc = (option as SelectOption).value;
                                const newSpecOptions = ENVELOPE_SPEC_OPTIONS[element]?.[newLoc];
                                handleCustomMeasureChange(`envl.${element}.loc_ins`, newLoc);
                                if (newSpecOptions) {
                                    handleCustomMeasureChange(`envl.${element}.spec`, newSpecOptions[0]);
                                }
                            }}
                        />
                    </div>
                )}
                {specOptions && (
                    <div className="field-group">
                        <label>{t(tl.retroFitSelector.insulation_spec)}</label>
                        <Select
                            value={{ value: elemData.spec ?? undefined, label: elemData.spec ? specLabels[elemData.spec] : undefined }}
                            options={specOptions.map(spec => ({ value: spec, label: specLabels[spec] }))}
                            style={{ width: "100%" }}
                            popupMatchSelectWidth={false}
                            onChange={(selected) => {
                                handleCustomMeasureChange(`envl.${element}.spec`, selected);
                                if (element === 'window') {
                                    const src = selected.value === '2WSV' ? usualElem : selected.value === 'PH' ? advancedElem : undefined;
                                    if (src) {
                                        handleCustomMeasureChange(`envl.${element}.U`, src.U);
                                        if (src.g != null) handleCustomMeasureChange(`envl.${element}.g`, src.g);
                                    }
                                }
                            }}
                        />
                    </div>
                )}
            </>
        );
    };

    const envelopeKeys = ['roof', 'ext_wall', 'basem_wall', 'floor', 'window', 'roof_window', 'door'] as const;

    const renderMeasureCheckboxGroup = (prefix: 'pre_applied' | 'to_apply'): React.ReactNode => {
        if (!currMeasuresData) return null;
        return (
            <div className="field-group" style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                {envelopeKeys.map(key => (
                    <Checkbox
                        key={key}
                        checked={currMeasuresData[prefix].envl[key]}
                        onChange={(e: CheckboxChangeEvent) =>
                            handleCustomMeasureChange(`${prefix}.envl.${key}`, e.target.checked)
                        }
                    >
                        <span style={{ fontWeight: currMeasuresData[prefix].envl[key] ? 700 : 400 }}>
                            {t(tl.measureLabels[key])}
                        </span>
                    </Checkbox>
                ))}
                <Checkbox
                    checked={currMeasuresData[prefix].other.h_peri}
                    onChange={(e: CheckboxChangeEvent) => {
                        handleCustomMeasureChange(`${prefix}.other.h_peri`, e.target.checked);
                        handleCustomMeasureChange(`${prefix}.other.hydr`, e.target.checked);
                    }}
                >
                    <span style={{ fontWeight: currMeasuresData[prefix].other.h_peri ? 700 : 400 }}>
                        {t(tl.measureLabels.heating)}
                    </span>
                </Checkbox>
            </div>
        );
    };

    const renderMeasureCard = (): React.ReactNode => {
        if (!currMeasuresData) return null;
        return (
            <div className="card">
                <p style={{ fontWeight: 600, fontSize: '0.9rem', marginBottom: '6px' }}>{t(tl.retroFitSelector.pre_applied)}</p>
                {renderMeasureCheckboxGroup('pre_applied')}
                <p style={{ fontWeight: 600, fontSize: '0.9rem', marginTop: '12px', marginBottom: '6px' }}>{t(tl.retroFitSelector.to_apply)}</p>
                {renderMeasureCheckboxGroup('to_apply')}
            </div>
        );
    };

    const items: CollapseProps['items'] = [
        {
            key: 'general',
            label: t(tl.retroFitSelector.overview),
            children: currHouseData && (
                <div className="card">
                    <h2>
                        {t(tl.retroFitSelector.build_type)}
                    </h2>
                    <div className="field-group">
                        <label>
                            {t(tl.retroFitSelector.build_type_iwu)}
                        </label>
                        <Select
                            value={buildingTypeOptions[currHouseData.iwu_size]}
                            options={Object.values(buildingTypeOptions)
                                .filter(s => s.value != "SFH" && s.value != "TH" && s.value != "AB")
                                .map(opt => {return {...opt, disabled: true}})
                            }
                            style={{ width: "100%" }}
                            popupMatchSelectWidth={false}
                            onChange={(_, option) => {
                                handleCustomHouseChange("iwu_size", (option as SelectOption).value)}
                            }
                        />
                    </div>
                    <div className="field-group">
                        <label>
                            {t(tl.retroFitSelector.build_age)}
                        </label>
                        <Select
                            value={ageClassOptions[currHouseData.iwu_age]}
                            options={
                            Object.values(ageClassOptions).map(opt => {
                                return {...opt, disabled: true}})
                            }
                            style={{ width: "100%" }}
                            popupMatchSelectWidth={false}
                            onChange={(_, option) => {
                                handleCustomHouseChange("iwu_age", (option as SelectOption).value)}
                            }
                        />
                    </div>
                    <h2>
                        {t(tl.retroFitSelector.dimensions)}
                    </h2>
                    <div className="field-group">
                        <label>
                            {t(tl.retroFitSelector.floor_space)}
                        </label>
                        <Space.Compact style={{ width: "100%" }}>
                            <InputNumber
                                value={(currHouseData.A_living)}
                                style={{ width: "100%" }}
                                min={0}
                                formatter={(value) => {
                                    return numberFormatHelper(value)
                                }}
                                parser={(value) => {
                                    return parseFloat(value ?? "0")
                                }}
                                onChange={(value) => handleCustomHouseChange("A_living", value)}
                            />
                            <Space.Addon>
                                {t(tl.units.sqm)}
                            </Space.Addon>
                        </Space.Compact>
                    </div>
                    <div className="field-group">
                        <label>
                            {t(tl.retroFitSelector.heated_floors)}
                        </label>
                        <Space.Compact style={{ width: "100%" }}>
                            <InputNumber
                                value={currHouseData.n_f}
                                style={{ width: "100%" }}
                                min={1}
                                formatter={(value) => {
                                    return numberFormatHelper(value, 0)
                                }}
                                parser={(value) => {
                                    return parseFloat(value ?? "0")
                                }}
                                onChange={(value) => handleCustomHouseChange("n_f", value)}
                            />
                            <Space.Addon>
                                {t(tl.units.pieces)}
                            </Space.Addon>
                        </Space.Compact>
                    </div>
                    <div className="field-group">
                        <label>
                            {t(tl.retroFitSelector.res_units)}
                        </label>
                        <Space.Compact style={{ width: "100%" }}>
                            <InputNumber
                                value={currHouseData.n_hu}
                                style={{ width: "100%" }}
                                min={1}
                                formatter={(value) => {
                                    return numberFormatHelper(value, 0)
                                }}
                                parser={(value) => {
                                    return parseFloat(value ?? "0")
                                }}
                                onChange={(value) => handleCustomHouseChange("n_hu", value)}
                            />
                            <Space.Addon>
                                {t(tl.units.pieces)}
                            </Space.Addon>
                        </Space.Compact>
                    </div>
                </div>
            ),
        },
        {
            key: 'measures',
            label: t(tl.retroFitSelector.measures_panel),
            children: renderMeasureCard(),
        },
        {
            key: 'envelope',
            label: t(tl.retroFitSelector.hull),
            children: currHouseData && (
                <div className="card">
                    <Collapse
                        ghost
                        size="small"
                        defaultActiveKey={[]}
                        items={(['roof', 'ext_wall', 'basem_wall', 'floor', 'window', 'roof_window', 'door'] as const).map(element => ({
                            key: element,
                            label: t(tl.measureLabels[element]),
                            children: (
                                <>
                                    <div className="field-group">
                                        <label>{t(tl.retroFitSelector.area_full)}</label>
                                        <Space.Compact style={{ width: "100%" }}>
                                            <InputNumber
                                                value={currHouseData.envl[element].A.total}
                                                style={{ width: "100%" }}
                                                min={0}
                                                formatter={(value) => numberFormatHelper(value)}
                                                parser={(value) => parseFloat(value ?? "0")}
                                                onChange={(value) => handleCustomHouseChange(`envl.${element}.A.total`, value)}
                                            />
                                            <Space.Addon>{t(tl.units.sqm)}</Space.Addon>
                                        </Space.Compact>
                                    </div>
                                    {renderEnvelopeRetrofitFields(element)}
                                </>
                            ),
                        }))}
                    />
                </div>
            ),
        },
        {
            key: 'costs',
            label: t(tl.retroFitSelector.costs_panel),
            children: (
                <div className="card">
                    {(
                        [
                            { key: 'i_con',      label: t(tl.retroFitSelector.i_con),      unit: '',                   decimals: 1, min: 0 },
                            { key: 'i_loc',      label: t(tl.retroFitSelector.i_loc),      unit: '',                   decimals: 3, min: 0 },
                            { key: 'acc',        label: t(tl.retroFitSelector.acc),        unit: t(tl.units.percent),  decimals: 1, min: 0, scale: 100 },
                            { key: 'price_heat', label: t(tl.retroFitSelector.price_heat), unit: t(tl.units.euro_kwh), decimals: 2, min: 0 },
                            { key: 'price_el',   label: t(tl.retroFitSelector.price_el),   unit: t(tl.units.euro_kwh), decimals: 2, min: 0 },
                            { key: 'cop',        label: t(tl.retroFitSelector.cop),        unit: '',                   decimals: 1, min: 0.1 },
                        ] as { key: keyof RetrofitCostsUserParameters, label: string, unit: string, decimals: number, min: number, scale?: number }[]
                    ).map(({ key, label, unit, decimals, min, scale }) => (
                        <div key={key} className="field-group">
                            <label>{label}</label>
                            <Space.Compact style={{ width: "100%" }}>
                                <InputNumber
                                    value={scale ? costParams[key] * scale : costParams[key]}
                                    style={{ width: "100%" }}
                                    min={min}
                                    formatter={(v) => numberFormatHelper(v, decimals)}
                                    parser={(v) => parseFloat(v ?? "0")}
                                    onChange={(v) => v !== null && handleCostParamChange(key, scale ? v / scale : v)}
                                />
                                {unit && <Space.Addon style={{ whiteSpace: 'nowrap' }}>{unit}</Space.Addon>}
                            </Space.Compact>
                        </div>
                    ))}
                    {(() => {
                        const isModified = (Object.keys(defaultCostParams) as (keyof RetrofitCostsUserParameters)[])
                            .some(k => costParams[k] !== defaultCostParams[k]);
                        return (
                            <div style={{ marginTop: 8, display: 'flex', justifyContent: 'flex-end' }}>
                                <Button
                                    size="small"
                                    type={isModified ? 'primary' : 'default'}
                                    onClick={handleResetCostParams}
                                >
                                    {t(tl.retroFitSelector.reset_costs)}
                                </Button>
                            </div>
                        );
                    })()}
                </div>
            ),
        },
    ];

    return (
        <>
            {currHouseData && (
                <div className="container">
                    <Collapse
                        accordion={false}
                        defaultActiveKey={[]}
                        items={items}
                        style={{ background: "#add8f60f", minWidth: minWidth - 2 + "px" }}
                        expandIconPlacement="end"
                        expandIcon={({ isActive }) => (
                            <RightOutlined
                                rotate={isActive ? 90 : 0}
                                style={{fontSize: 24, display: "flex", alignSelf: "center" }}
                            />
                        )}
                    />
                </div>
            )}
        </>
    )
};


export default RetrofitSelector;