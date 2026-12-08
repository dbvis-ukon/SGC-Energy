import type {ReactNode} from 'react';
import {Button, Collapse, InputNumber, Select, Space, Switch, Tooltip} from 'antd';
import {RightOutlined, UndoOutlined} from "@ant-design/icons";
import {TranslationPath} from "../../../../../translation-handler/translations.ts";
import {useScenarioParameterContext} from "../../../contexts/data/parameter-context/ScenarioParameterContext.tsx";
import {useTranslationContext} from "../../../../../translation-handler/translation-context.tsx";
import {
    DNCatalogEntry,
    DNReference,
    NetworkBeta,
    NetworkCosts,
    NetworkOM,
    NetworkParams
} from "../../../../../api-handler/optimization-data-types.ts";
import {NetworkPhysicalParamKey} from "../../../contexts/data/parameter-context/scenario-parameter-helper.ts";
import "./settings-editor.css";


interface RowDef {
    label: TranslationPath;
    value: number;
    defaultValue: number;
    decimals: number;
    onChange: (v: number) => void;
    unit?: TranslationPath; // omitted for dimensionless factors (power/simultaneity factors, COP)
    min?: number;
}

interface SubgroupDef {
    key: string;
    heading: TranslationPath;
    rows?: RowDef[];
    extra?: ReactNode; // rendered after rows — for content that doesn't fit RowDef (e.g. DN selects)
}

// top-level: Wärmenetz / Stromnetz / Heiztechnologien / Sanierungen — everything else (cost,
// lifetime, physical parameters alike) sorted into whichever of these four it belongs to.
// Rendered as a Collapse-in-Collapse (outer = category, inner = subgroup), analog to the
// established nested-Collapse pattern in ClusterInfoViewer.tsx. A category with no further
// subdivision (Sanierungen) skips the inner Collapse and renders its row(s) directly.
interface CategoryDef {
    key: string;
    heading: TranslationPath;
    subgroups?: SubgroupDef[];
    rows?: RowDef[];
}

// Network cost, lifetime & physical parameters (NetworkParams.costs / .beta / top-level scalars)
// — applies to every fix_tec option (hp/dh/optimal/individual alike), unlike the
// "Individuell"-only tech-mix/retrofit overrides. Rendered inside a Modal opened from the gear
// icon in ScenarioMapSidebar.tsx, so it's reachable regardless of which scenario/tab is shown.
// readOnly: values stay visible (what the precomputed scenarios use) but can't be edited, e.g. when locked
const NetworkParamsEditor = ({readOnly = false}: { readOnly?: boolean }) => {
    const {
        networkParams, defaultNetworkParams, dnCatalog, updateBaseNetworkParam, updateNetworkSectionParam,
        updateNetworkDnReference
    } = useScenarioParameterContext()
    const {t, tl, numberFormatHelper, numberParseHelper} = useTranslationContext();

    const costRow = (
        key: keyof NetworkCosts, label: TranslationPath, unit: TranslationPath, decimals: number, scale?: number,
    ): RowDef => ({
        label, unit, decimals,
        value: scale ? networkParams.costs[key] * scale : networkParams.costs[key],
        defaultValue: scale ? defaultNetworkParams.costs[key] * scale : defaultNetworkParams.costs[key],
        onChange: (v) => updateNetworkSectionParam('costs', key, scale ? v / scale : v),
    });

    const betaRow = (key: keyof NetworkBeta): RowDef => ({
        label: tl.scenario.network_lifetime_label, unit: tl.units.years, decimals: 0,
        value: networkParams.beta[key],
        defaultValue: defaultNetworkParams.beta[key],
        onChange: (v) => updateNetworkSectionParam('beta', key, v),
    });

    // O&M rates are stored as a CAPEX fraction, shown as percent
    const omRow = (key: keyof NetworkOM): RowDef => ({
        label: tl.scenario.network_om_label, unit: tl.units.percent, decimals: 1,
        value: networkParams.f_OM[key] * 100,
        defaultValue: defaultNetworkParams.f_OM[key] * 100,
        onChange: (v) => updateNetworkSectionParam('f_OM', key, v / 100),
    });

    const physRow = (
        key: NetworkPhysicalParamKey, label: TranslationPath, decimals: number, min: number = 0, unit?: TranslationPath, scale?: number,
    ): RowDef => ({
        label, unit, decimals, min,
        value: scale ? networkParams[key] * scale : networkParams[key],
        defaultValue: scale ? defaultNetworkParams[key] * scale : defaultNetworkParams[key],
        onChange: (v) => updateBaseNetworkParam(key, scale ? v / scale : v),
    });

    const dnOptions = (entries: DNCatalogEntry[]) => entries.map(d => ({value: d.name, label: d.name}));

    // one role (backbone/cluster/source) as a small labeled block with its two DN selects —
    // 'reference' supplies the pipe's physical data, 'reference_flow' just bounds q permissively
    const dnRoleBlock = (role: keyof NetworkParams['dn_reference'], roleLabel: TranslationPath, entries: DNCatalogEntry[]) => (
        <div key={role} style={{display: 'flex', flexDirection: 'column', gap: 4}}>
            <span style={{fontSize: 12, fontWeight: 600, color: '#666'}}>{t(roleLabel)}</span>
            {(['reference', 'reference_flow'] as (keyof DNReference)[]).map(field => {
                const value = networkParams.dn_reference[role][field];
                const defaultValue = defaultNetworkParams.dn_reference[role][field];
                return (
                    <div key={field}
                         style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8}}>
                        <span style={{fontSize: 13, color: '#333', flex: 1}}>
                            {t(field === 'reference' ? tl.scenario.network_dn_reference_label : tl.scenario.network_dn_reference_flow_label)}
                        </span>
                        <Select
                            size="small"
                            style={{width: 150}}
                            value={value}
                            options={dnOptions(entries)}
                            onChange={(v) => updateNetworkDnReference(role, field, v)}
                            disabled={readOnly}
                        />
                        {!readOnly && <Tooltip title={t(tl.retroFitSelector.reset_costs)}>
                            <Button
                                type="text"
                                size="small"
                                icon={<UndoOutlined/>}
                                disabled={readOnly || value === defaultValue}
                                onClick={() => updateNetworkDnReference(role, field, defaultValue)}
                                style={{color: value === defaultValue ? '#ccc' : '#666'}}
                            />
                        </Tooltip>}
                    </div>
                );
            })}
        </div>
    );

    // backbone + cluster DN references, plus the per-building-vs-per-metre house connection
    // pricing toggle — rendered inside the 'pipe' subgroup
    const dnCatalogSection = dnCatalog && (
        <div style={{display: 'flex', flexDirection: 'column', gap: 12, marginTop: 6}}>
            {dnRoleBlock('backbone', tl.scenario.network_dn_role_backbone, dnCatalog.backbone)}
            {dnRoleBlock('cluster', tl.scenario.network_dn_role_cluster, dnCatalog.cluster)}
            <div style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8}}>
                <span style={{
                    fontSize: 13,
                    color: '#333',
                    flex: 1
                }}>{t(tl.scenario.network_hc_cost_by_length_label)}</span>
                <Switch size="small"
                        checked={networkParams.hc_cost_by_length}
                        onChange={(checked) => updateBaseNetworkParam("hc_cost_by_length", checked)}
                        disabled={readOnly}/>
            </div>
        </div>
    );

    // source (plant link) DN reference — rendered inside the 'lshp' subgroup; the source pipe is
    // oversized on purpose, so it may reference either catalog
    const dnSourceSection = dnCatalog && (
        <div style={{marginTop: 6}}>
            {dnRoleBlock('source', tl.scenario.network_dn_role_source, [...dnCatalog.backbone, ...dnCatalog.cluster])}
        </div>
    );

    const categories: CategoryDef[] = [
        {
            key: 'dh',
            heading: tl.scenario.network_param_category_dh,
            subgroups: [
                {
                    key: 'price', heading: tl.scenario.network_cost_group_prices, rows: [
                        costRow('heat', tl.retroFitSelector.price_heat, tl.units.euro_kwh, 2),
                    ]
                },
                {
                    key: 'pipe', heading: tl.scenario.scenario_cost_pipe, rows: [
                        betaRow('pipe'),
                        omRow('pipe'),
                    ], extra: dnCatalogSection
                },
                // large-scale heat pump investment (costs.lshp) vs. circulation pump operation
                // (costs.pump_op, shown elsewhere as it's an annual result, not a param here)
                {
                    key: 'lshp', heading: tl.scenario.network_param_group_dh_supply, rows: [
                        costRow('lshp', tl.scenario.network_cost_row_costs, tl.units.euro_mw, 0, 1_000_000),
                        costRow('lshp_fix', tl.scenario.network_cost_row_fix_costs, tl.units.euro, 0, 1_000_000),
                        physRow('cop_dh', tl.scenario.network_param_row_cop_dh, 1, 0.1),
                        physRow('eta_pump', tl.scenario.network_param_row_eta_pump, 2, 0.01),
                        betaRow('lshp'),
                        omRow('lshp'),
                    ], extra: dnSourceSection
                },
                {
                    key: 'grid_char', heading: tl.scenario.network_param_group_grid_characteristics, rows: [
                        physRow('pow_fac_dh', tl.scenario.network_param_row_power_factor, 2),
                        physRow('mu_dh', tl.scenario.network_param_row_utilization, 2),
                        physRow('delta_p_min', tl.scenario.network_param_row_delta_p_min, 1, 0, tl.units.bar),
                    ]
                },
                {
                    key: 'temp', heading: tl.scenario.network_param_group_dh_temp, rows: [
                        physRow('T_max', tl.scenario.network_param_row_temp_max, 0, 0, tl.units.celsius),
                        physRow('T_ret', tl.scenario.network_param_row_temp_ret, 0, 0, tl.units.celsius),
                    ]
                },
            ],
        },
        {
            key: 'electric',
            heading: tl.scenario.network_param_category_electric,
            subgroups: [
                {
                    key: 'price', heading: tl.scenario.network_cost_group_prices, rows: [
                        costRow('elec', tl.retroFitSelector.price_el, tl.units.euro_kwh, 2),
                    ]
                },
                {
                    key: 'cable', heading: tl.scenario.scenario_cost_cable, rows: [
                        costRow('cable', tl.scenario.network_cost_row_grid, tl.units.euro_meter, 0, 1000),
                        costRow('cable_hc', tl.scenario.network_cost_row_house_connection, tl.units.euro_meter, 0, 1000),
                        betaRow('cable'),
                        omRow('cable'),
                    ]
                },
                {
                    key: 'trafo', heading: tl.scenario.scenario_cost_trafo, rows: [
                        costRow('trafo', tl.scenario.network_cost_row_costs, tl.units.euro_mw, 0, 1_000_000),
                        betaRow('trafo'),
                        omRow('trafo'),
                    ]
                },
                {
                    key: 'grid_char', heading: tl.scenario.network_param_group_grid_characteristics, rows: [
                        physRow('pow_fac_e', tl.scenario.network_param_row_power_factor, 2),
                        physRow('mu_e', tl.scenario.network_param_row_utilization, 2),
                    ]
                },
            ],
        },
        {
            key: 'heating',
            heading: tl.scenario.network_param_category_heating,
            subgroups: [
                // costs.hp/costs.dh are dead fields — HP/DH investment comes from the per-cluster
                // hp_cost_fn_linear/dh_cost_fn_linear, so no costRow here
                {
                    key: 'hp', heading: tl.scenario.scenario_cost_hp, rows: [
                        physRow('cop', tl.scenario.network_param_row_cop, 1, 0.1),
                        betaRow('hp'),
                        omRow('hp'),
                    ]
                },
                // fixed house-connection cost now comes from the cluster DN class's
                // service_connection catalog value (see dnCatalogSection above), not a free cost
                {
                    key: 'dh', heading: tl.scenario.scenario_cost_dh, rows: [
                        betaRow('dh_install'),
                        omRow('dh_install'),
                    ]
                },
            ],
        },
        {
            key: 'retrofit',
            heading: tl.scenario.network_param_category_retrofit,
            // retrofit belongs to a different model entirely (RetrofitCostsUserParameters), no
            // cost field here — only the lifetime used by the network solve's annuity calculation
            rows: [betaRow('retrofit'), omRow('retrofit')],
        },
        {
            key: 'general',
            heading: tl.scenario.network_param_category_general,
            // discount rate applies across all beta lifetimes above, not just one category
            rows: [physRow('delta', tl.scenario.network_param_row_interest_rate, 2, 0, tl.units.percent, 100)],
        },
    ];

    const renderRow = ({label, value, defaultValue, decimals, onChange, unit, min = 0}: RowDef) => (
        <div key={label} style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8}}>
            <span style={{fontSize: 13, color: '#333', flex: 1}}>{t(label)}</span>
            <Space.Compact style={{width: 150}}>
                <InputNumber
                    size="small"
                    value={value}
                    style={{width: '100%'}}
                    min={min}
                    step={10 ** -decimals}
                    formatter={(v) => numberFormatHelper(v, decimals)}
                    parser={(v) => numberParseHelper(v)}
                    onChange={(v) => v !== null && onChange(v)}
                    readOnly={readOnly}
                    controls={!readOnly} // no step arrows, readOnly keeps the value selectable for copying
                />
                {unit && <Space.Addon style={{whiteSpace: 'nowrap', color: '#333'}}>{t(unit)}</Space.Addon>}
            </Space.Compact>
            {!readOnly && <Tooltip title={t(tl.retroFitSelector.reset_costs)}>
                <Button
                    type="text"
                    size="small"
                    icon={<UndoOutlined/>}
                    disabled={readOnly || value === defaultValue}
                    onClick={() => onChange(defaultValue)}
                    style={{color: value === defaultValue ? '#ccc' : '#666'}}
                />
            </Tooltip>}
        </div>
    );

    const renderRows = (rows: RowDef[]) => (
        <div style={{display: 'flex', flexDirection: 'column', gap: 6}}>
            {rows.map(renderRow)}
        </div>
    );

    const collapseLabel = (heading: TranslationPath) => (
        <span style={{color: '#000', fontSize: 13}}>{t(heading)}</span>
    );

    return (
        <div className={readOnly ? "network-params-readonly" : undefined}>
            <Collapse
                ghost
                size="small"
                defaultActiveKey={[]}
                expandIconPlacement="end"
                expandIcon={({isActive}) => (
                    <RightOutlined rotate={isActive ? 90 : 0} style={{color: '#666'}}/>
                )}
                items={categories.map(({key, heading, subgroups, rows}) => ({
                    key,
                    label: collapseLabel(heading),
                    children: subgroups ? (
                        <Collapse
                            ghost
                            size="small"
                            defaultActiveKey={[]}
                            expandIconPlacement="end"
                            expandIcon={({isActive}) => (
                                <RightOutlined rotate={isActive ? 90 : 0} style={{color: '#666'}}/>
                            )}
                            items={subgroups.map(({key: subKey, heading: subHeading, rows: subRows, extra}) => ({
                                key: subKey,
                                label: collapseLabel(subHeading),
                                children: <>{renderRows(subRows ?? [])}{extra}</>,
                            }))}
                        />
                    ) : renderRows(rows ?? []),
                }))}
            />
            <div style={{fontSize: 12, color: "var(--color-text-tertiary, #6b7280)", marginTop: 8}}>
                {t(tl.retroFitResult.prices_net_vat)}
            </div>
        </div>
    );
};
export default NetworkParamsEditor;
