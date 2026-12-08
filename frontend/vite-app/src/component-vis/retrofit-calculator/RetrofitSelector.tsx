import React, {useMemo} from "react";

import '../retrofit-calculator/retrofit.css';
import {
    BaseEnvelopeResponse,
    InputHouseDataResponse,
    MeasureCatalogResponse,
    RebuildHouseOptions,
    RetrofitCostsUserParameters,
    RetrofitDataResponse
} from "../../api-handler/optimization-data-types.ts";
import {SelectOption} from "../../component-ui/ui-helper/types.ts";

import {
    Button,
    Collapse,
    type CollapseProps,
    InputNumber,
    Select,
    Space,
    Tag
} from 'antd';

import {RightOutlined} from "@ant-design/icons";
import {useTranslationContext} from "../../translation-handler/translation-context.tsx";
import RetrofitEnvelopeElementEditor from "./RetrofitEnvelopeElementEditor.tsx";
import RetrofitMeasureStatus, {MeasureStatus, statusFromFlags} from "./RetrofitMeasureStatus.tsx";
import type {RetrofitReference} from "./RetrofitWrapper.tsx";
import {ExplainerTerm} from "../../component-ui/ui-helper/info-icon/ExplainerTerm.tsx";
import {ExplainerInfoText} from "../../component-ui/ui-helper/info-icon/ExplainerInfo.tsx";
import type {ExplainerKey} from "../../component-ui/ui-helper/info-icon/texts/index.ts";


const ENVELOPE_KEYS: (keyof BaseEnvelopeResponse)[] = [
    'roof', 'ceiling', 'ext_wall', 'basem_wall', 'ground_wall',
    'floor', 'cellar_ceiling', 'window', 'roof_window', 'door',
];

interface CostField {
    key: keyof RetrofitCostsUserParameters,
    label: string,
    unit: string,
    decimals: number,
    min: number,
    scale?: number
}

interface CostSection {
    title?: string,
    fields: CostField[]
}

interface RetrofitSelectorProps {
    houseLookup: Map<string, InputHouseDataResponse>,
    measuresLookup: Map<string, RetrofitDataResponse>,
    reference: RetrofitReference,
    measureCatalog: MeasureCatalogResponse,
    selectedHouseOption: SelectOption,
    handleCustomHouseChange: (path: string, value: unknown) => void,
    handleCustomMeasureChange: (path: string, value: unknown) => void,
    handleRebuild: (iwuSize: string, iwuAge: string, changedOptions?: RebuildHouseOptions) => void,
    costParams: RetrofitCostsUserParameters,
    defaultCostParams: RetrofitCostsUserParameters,
    handleCostParamChange: (key: keyof RetrofitCostsUserParameters, value: number) => void,
    handleResetCostParams: () => void,
}

const RetrofitSelector: React.FC<RetrofitSelectorProps> = (
    {
        houseLookup,
        measuresLookup,
        reference,
        measureCatalog,
        selectedHouseOption,
        handleCustomHouseChange,
        handleCustomMeasureChange,
        handleRebuild,
        costParams,
        defaultCostParams,
        handleCostParamChange,
        handleResetCostParams,
    }: RetrofitSelectorProps
) => {

    const {t, tl, numberFormatHelper, numberParseHelper} = useTranslationContext();

    const currHouseData: InputHouseDataResponse | undefined = useMemo(
        () => houseLookup.get(selectedHouseOption.value),
        [selectedHouseOption, houseLookup]
    );

    // attic state only matters for pitched parts
    const hasPitchedRoof = Object.values(currHouseData?.part_roof_types ?? {}).some(type => type !== "FR");

    const currMeasuresData: RetrofitDataResponse | undefined = useMemo(
        () => measuresLookup.get(selectedHouseOption.value),
        [selectedHouseOption, measuresLookup]
    );

    // filter on the reference, so editing an area to 0 doesn't hide the element
    const envelopeKeys = useMemo(
        () => ENVELOPE_KEYS.filter(key => reference.house.envl[key].A.total > 0),
        [reference]
    );

    const buildingTypeLabels = useMemo<Record<string, string>>(() => Object.fromEntries(
        Object.entries(tl.buildingType).map(([key, path]) => [key, t(path)])
    ), [t, tl]);

    const ageClassLabels = useMemo<Record<string, string>>(() => Object.fromEntries(
        Object.entries(tl.buildingAgeClass).map(([key, path]) => [key, t(path)])
    ), [t, tl]);


    // h_peri and hydr are toggled together as one heating measure
    const handleHeatingStatusChange = (next: MeasureStatus) => {
        for (const key of ["h_peri", "hydr"]) {
            handleCustomMeasureChange(`pre_applied.other.${key}`, next === "pre");
            handleCustomMeasureChange(`to_apply.other.${key}`, next === "planned");
        }
    };

    const renderTechCard = (): React.ReactNode => {
        if (!currMeasuresData) return null;
        return (
            <div className="card">
                <h2><ExplainerTerm term={tl.measureLabels.heating}/></h2>
                <RetrofitMeasureStatus
                    value={statusFromFlags(currMeasuresData.pre_applied.other.h_peri, currMeasuresData.to_apply.other.h_peri)}
                    onChange={handleHeatingStatusChange}
                />
            </div>
        );
    };

    const sel = tl.retroFitSelector;
    const pct = t(tl.units.percent);
    const pctPa = t(tl.units.percent_pa);
    const years = t(tl.units.years);
    const euroKwh = t(tl.units.euro_kwh);
    const costFieldGroups: { key: string, title: string, info?: ExplainerKey, sections: CostSection[] }[] = [
        {
            key: 'construction',
            title: t(sel.costs_group_construction),
            sections: [{
                fields: [
                    {key: 'i_con', label: t(sel.i_con), unit: '', decimals: 1, min: 0},
                    {key: 'i_loc', label: t(sel.i_loc), unit: '', decimals: 3, min: 0},
                    {key: 'acc', label: t(sel.acc), unit: pct, decimals: 1, min: 0, scale: 100},
                ],
            }],
        },
        {
            key: 'energy',
            title: t(sel.costs_group_energy),
            info: 'energy_costs',
            sections: [{
                fields: [
                    {key: 'price_heat', label: t(sel.price_heat), unit: euroKwh, decimals: 2, min: 0},
                    {key: 'price_el', label: t(sel.price_el), unit: euroKwh, decimals: 2, min: 0},
                ],
            }],
        },
        {
            key: 'hp',
            title: t(sel.costs_group_hp),
            sections: [{
                fields: [
                    {key: 'cop', label: t(sel.cop), unit: '', decimals: 1, min: 0.1},
                    {key: 'beta_hp', label: t(sel.beta_hp), unit: years, decimals: 0, min: 1},
                    {key: 'f_om_hp', label: t(sel.f_om_hp), unit: pctPa, decimals: 1, min: 0, scale: 100},
                ],
            }],
        },
        {
            key: 'dh',
            title: t(sel.costs_group_dh),
            sections: [
                {
                    title: t(sel.costs_sub_dh_install),
                    fields: [
                        {key: 'beta_dh_install', label: t(sel.beta_dh_install), unit: years, decimals: 0, min: 1},
                        {key: 'f_om_dh_install', label: t(sel.f_om_dh_install), unit: pctPa, decimals: 1, min: 0, scale: 100},
                    ],
                },
                {
                    title: t(sel.costs_sub_dh_connect),
                    fields: [
                        {key: 'beta_dh_connect', label: t(sel.beta_dh_connect), unit: years, decimals: 0, min: 1},
                        {key: 'f_om_dh_connect', label: t(sel.f_om_dh_connect), unit: pctPa, decimals: 1, min: 0, scale: 100},
                    ],
                },
            ],
        },
        {
            key: 'finance',
            title: t(sel.costs_group_finance),
            sections: [{
                fields: [
                    {key: 'delta', label: t(sel.delta), unit: pct, decimals: 1, min: 0, scale: 100},
                ],
            }],
        },
    ];

    const items: CollapseProps['items'] = [
        {
            key: 'general',
            label: t(tl.retroFitSelector.overview),
            children: currHouseData && (
                <div className="card">
                    <h2>
                        {t(tl.retroFitSelector.build_type)}
                    </h2>
                    {[
                        {
                            label: t(tl.retroFitSelector.build_type_iwu),
                            value: currHouseData.iwu_size,
                            labels: buildingTypeLabels,
                            onChange: (size: string) => handleRebuild(size, currHouseData.iwu_age),
                        },
                        {
                            label: t(tl.retroFitSelector.build_age),
                            value: currHouseData.iwu_age,
                            labels: ageClassLabels,
                            onChange: (age: string) => handleRebuild(currHouseData.iwu_size, age),
                        },
                        ...(hasPitchedRoof && currHouseData.attic_heated != undefined ? [{
                            label: t(tl.retroFitSelector.attic),
                            value: currHouseData.attic_heated ? "heated" : "unheated",
                            labels: {
                                heated: t(tl.retroFitSelector.heated),
                                unheated: t(tl.retroFitSelector.unheated),
                            },
                            onChange: (state: string) => handleRebuild(
                                currHouseData.iwu_size, currHouseData.iwu_age, {atticHeated: state === "heated"}),
                        }] : []),
                        {
                            label: t(tl.retroFitSelector.heritage),
                            value: currHouseData.heritage_protected ? "protected" : "not_protected",
                            labels: {
                                protected: t(tl.retroFitSelector.protected),
                                not_protected: t(tl.retroFitSelector.not_protected),
                            },
                            onChange: (state: string) => handleRebuild(
                                currHouseData.iwu_size, currHouseData.iwu_age,
                                {heritageProtected: state === "protected"}),
                        },
                    ].map(row => (
                        <div key={row.label} className="field-group">
                            <label>{row.label}</label>
                            <Select
                                value={row.value}
                                options={Object.entries(row.labels).map(([value, label]) => ({value, label}))}
                                onChange={row.onChange}
                                style={{width: "100%"}}
                            />
                        </div>
                    ))}
                    {[
                        currHouseData.has_cellar != undefined && {
                            label: t(tl.retroFitSelector.cellar),
                            value: t(currHouseData.has_cellar
                                ? tl.retroFitSelector.unheated
                                : tl.retroFitSelector.not_present),
                        },
                    ].filter((row): row is { label: string, value: string } => !!row).map(row => (
                        <div key={row.label} className="field-group field-group--inline">
                            <label>{row.label}</label>
                            <span style={{textAlign: "right"}}>{row.value}</span>
                        </div>
                    ))}
                    <h2>
                        {t(tl.retroFitSelector.dimensions)}
                    </h2>
                    <div className="field-group">
                        <label>
                            {t(tl.retroFitSelector.floor_space)}
                        </label>
                        <Space.Compact style={{width: "100%"}}>
                            <InputNumber
                                value={(currHouseData.A_living)}
                                style={{width: "100%"}}
                                min={0}
                                formatter={(value) => {
                                    return numberFormatHelper(value, 0)
                                }}
                                parser={(value) => {
                                    return numberParseHelper(value)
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
                        <Space.Compact style={{width: "100%"}}>
                            <InputNumber
                                value={currHouseData.n_f}
                                style={{width: "100%"}}
                                min={1}
                                formatter={(value) => {
                                    return numberFormatHelper(value, 0)
                                }}
                                parser={(value) => {
                                    return numberParseHelper(value)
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
                        <Space.Compact style={{width: "100%"}}>
                            <InputNumber
                                value={currHouseData.n_hu}
                                style={{width: "100%"}}
                                min={1}
                                formatter={(value) => {
                                    return numberFormatHelper(value, 0)
                                }}
                                parser={(value) => {
                                    return numberParseHelper(value)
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
            key: 'envelope',
            label: t(tl.retroFitSelector.hull),
            children: currHouseData && currMeasuresData && (
                <div className="card">
                    <Collapse
                        ghost
                        size="small"
                        defaultActiveKey={[]}
                        items={envelopeKeys.map(element => {
                            const status = statusFromFlags(
                                currMeasuresData.pre_applied.envl[element],
                                currMeasuresData.to_apply.envl[element],
                            );
                            return {
                                key: element,
                                label: (
                                    <span>
                                        <ExplainerTerm term={tl.measureLabels[element]}/>
                                        {status !== "none" && (
                                            <Tag
                                                color={status === "planned" ? "blue" : "default"}
                                                style={{marginLeft: 8}}
                                            >
                                                {t(status === "planned"
                                                    ? tl.retroFitSelector.status_planned
                                                    : tl.retroFitSelector.status_pre)}
                                            </Tag>
                                        )}
                                    </span>
                                ),
                                children: (
                                    <RetrofitEnvelopeElementEditor
                                        element={element}
                                        houseElem={currHouseData.envl[element]}
                                        measureElem={currMeasuresData.envl[element]}
                                        catalogEntry={measureCatalog[element]}
                                        allowedSpecs={currHouseData.allowed_specs?.[element]}
                                        usualInsulation={reference.usual.envl[element].insulation[0]}
                                        advancedInsulation={reference.advanced.envl[element].insulation[0]}
                                        usualSpec={reference.usual.envl[element].spec}
                                        status={status}
                                        handleCustomHouseChange={handleCustomHouseChange}
                                        handleCustomMeasureChange={handleCustomMeasureChange}
                                    />
                                ),
                            };
                        })}
                    />
                </div>
            ),
        },
        {
            key: 'tech',
            label: t(tl.retroFitSelector.tech_panel),
            children: renderTechCard(),
        },
        {
            key: 'costs',
            label: t(tl.retroFitSelector.costs_panel),
            children: (
                <div className="card">
                    <Collapse
                        ghost
                        size="small"
                        defaultActiveKey={[]}
                        items={costFieldGroups.map(group => ({
                            key: group.key,
                            label: group.info
                                ? <ExplainerInfoText info={group.info}>{group.title}</ExplainerInfoText>
                                : group.title,
                            children: group.sections.map((section, i) => (
                                <React.Fragment key={i}>
                                    {section.title && <h3>{section.title}</h3>}
                                    {section.fields.map(({key, label, unit, decimals, min, scale}) => (
                                        <div key={key} className="field-group">
                                            <label>{label}</label>
                                            <Space.Compact style={{width: "100%"}}>
                                                <InputNumber
                                                    value={scale ? costParams[key] * scale : costParams[key]}
                                                    style={{width: "100%"}}
                                                    min={min}
                                                    formatter={(v) => numberFormatHelper(v, decimals)}
                                                    parser={(v) => numberParseHelper(v)}
                                                    onChange={(v) => v !== null && handleCostParamChange(key, scale ? v / scale : v)}
                                                />
                                                {unit && <Space.Addon style={{whiteSpace: 'nowrap'}}>{unit}</Space.Addon>}
                                            </Space.Compact>
                                        </div>
                                    ))}
                                </React.Fragment>
                            )),
                        }))}
                    />
                    {(() => {
                        const isModified = (Object.keys(defaultCostParams) as (keyof RetrofitCostsUserParameters)[])
                            .some(k => costParams[k] !== defaultCostParams[k]);
                        return (
                            <div style={{marginTop: 8, display: 'flex', justifyContent: 'flex-end'}}>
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
                    {/* every panel is its own card, styled like the result cards (retrofit.css) */}
                    <Collapse
                        className="retrofit-sidebar-collapse"
                        bordered={false}
                        accordion={false}
                        defaultActiveKey={[]}
                        items={items}
                        expandIconPlacement="end"
                        expandIcon={({isActive}) => (
                            <RightOutlined
                                rotate={isActive ? 90 : 0}
                                style={{fontSize: 14}}
                            />
                        )}
                    />
                </div>
            )}
        </>
    )
};


export default RetrofitSelector;