////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////
//// Retrofit Model:


////////////////////////////////////////////////////////////
// Requests

// Envelope measure spec, mirrored from opt (ENVELOPE_MEASURES keys)
export type MeasureSpec =
    | "rafter_and_extra_layer" | "i_joists" | "warm_roof" | "warm_roof_replace"
    | "accessible" | "nonaccessible" | "accessible_replace"
    | "etics" | "etics_replace" | "cavity_fill" | "interior"
    | "top_screed" | "top_floorboards" | "below" | "below_clad"
    | "2wsv" | "3wsv" | "ph"
    | "insulated" | "insulated_ph"

export interface AppliedInsulation {
    spec: MeasureSpec          // key into the element's ENVELOPE_MEASURES entry
    d: number                  // insulation thickness of this measure (m)
}

export interface RetrofitEnvelopeElementRequest {
    insulation: AppliedInsulation[]  // combined insulation measures of opaque elements
    U?: number | null          // thermal transmittance after retrofit (W/(m²·K))
    g?: number | null          // energy transmittance of glass (g-value)
    f_incl: number | OrientationResponse  // inclination correction factor after retrofit
    spec?: MeasureSpec | null  // replacement measure of openings (window, roof_window, door)
}

export interface RetrofitEnvelopeRequest {
    roof: RetrofitEnvelopeElementRequest
    ceiling: RetrofitEnvelopeElementRequest
    ext_wall: RetrofitEnvelopeElementRequest
    basem_wall: RetrofitEnvelopeElementRequest
    ground_wall: RetrofitEnvelopeElementRequest
    floor: RetrofitEnvelopeElementRequest
    cellar_ceiling: RetrofitEnvelopeElementRequest
    window: RetrofitEnvelopeElementRequest
    roof_window: RetrofitEnvelopeElementRequest
    door: RetrofitEnvelopeElementRequest
}

// Measure catalog, mirrored from opt (ENVELOPE_MEASURES)
export interface RetrofitCostsParametersABResponse {
    a: number
    b: number
    regr: string               // regression function "lin" or "exp"
    i_ref?: string | null      // key of reference price index, defaults to i_con_2015
}

export interface InsulationLayerResponse {
    lam: number                // effective thermal conductivity (W/(m·K))
    d_max?: number | null      // max layer thickness (m), null = unlimited
}

export interface MeasureTypeResponse {
    replace: boolean           // existing removable layers are removed; openings always true
    removal_variant: boolean   // base measure plus stripping; offered only if r_removable > 0
    heritage_alt: MeasureSpec | null  // replacement on listed buildings; null = allowed
    costs: RetrofitCostsParametersABResponse | Record<string, RetrofitCostsParametersABResponse>  // record: by house size
    layers: InsulationLayerResponse[]  // opaque: filled in order, e.g. rafter zone then extra layer
    r_cladding: number         // opaque: R of cladding/plaster added by the measure (m²·K/W)
    d_max?: number | null      // opaque: max total thickness (m)
    U?: number | null          // openings: thermal transmittance after replacement (W/(m²·K))
    g?: number | null          // windows: energy transmittance of glass after replacement
}

export type MeasureCatalogResponse = Record<keyof RetrofitEnvelopeRequest, Partial<Record<MeasureSpec, MeasureTypeResponse>>>

export interface EnvelopeBooleanFlags {
    roof: boolean
    ceiling: boolean
    ext_wall: boolean
    basem_wall: boolean
    ground_wall: boolean
    floor: boolean
    cellar_ceiling: boolean
    window: boolean
    roof_window: boolean
    door: boolean
}

export interface OtherMeasuresBooleanFlags {
    h_peri: boolean
    hydr: boolean
    archi?: boolean | null
    scaff?: boolean | null
    cons?: boolean | null
}

export interface RetrofitMeasureSelectionRequest {
    envl: EnvelopeBooleanFlags
    other: OtherMeasuresBooleanFlags
}

export interface RetrofitDataResponse {
    id: number
    name?: string | null
    envl: RetrofitEnvelopeRequest
    U_TB: number
    n_50?: number | null
    q_50?: number | null
    h: unknown   // not editable in UI
    w: unknown   // not editable in UI
    pre_applied: RetrofitMeasureSelectionRequest
    to_apply: RetrofitMeasureSelectionRequest
}

export interface CustomHouseInputDataRequest {
    existing_id: number;
    new_input: InputHouseDataResponse;
    new_retrofit: RetrofitDataResponse;
    cost_params?: RetrofitCostsUserParameters;
}

export interface RebuildHouseRequest {
    id: number;
    iwu_size: string;
    iwu_age: string;
    attic_heated?: boolean; // user override, else TABULA attic_cond
    heritage_protected?: boolean; // user override, else building meta
}

export interface RebuildHouseOptions {
    atticHeated?: boolean;
    heritageProtected?: boolean;
}

////////////////////////////////////////////////////////////
// Responses


export interface OrientationResponse {
    horizontal: number
    south: number
    southeast: number
    southwest: number
    east: number
    west: number
    northwest: number
    northeast: number
    north: number
}


export interface SurfaceAreaResponse {
    total: number
    av?: number // average surface area (e.g. of windows) in Square Meter (m^2)
    share?: number // percentage of surface area (e.g. window) relative to total area (e.g. exterior wall)
    orientation: OrientationResponse
}

// TABULA construction border, mirrored from opt
export type Border = "ext" | "unh" | "cellar" | "soil"

// TR/FR: roof surface is the envelope, UC: topmost ceiling against unheated attic
export type RoofType = "TR" | "FR" | "UC"

export interface EnvelopeElementResponse {
    A: SurfaceAreaResponse
    U: number // thermal transmittance in Watt per Square Meter and Kelvin (W/(m^2*K))
    r_0?: number | null // R of layers kept by any measure, incl. R_si/R_se (m^2*K/W)
    r_removable?: number | null // R of existing layers beyond r_0, removed by Replace (m^2*K/W)
    d_existing: number // existing insulation thickness, display only (m)
    F_X: number // temperature correction factor
    F_X_time?: number // temperature correction factor for time constant (only used for EFH_Stoch)
    f_incl: number | OrientationResponse  // inclination correction factor for transparent elements (f_neig, DIN-TS 18599-2 Table 7); scalar for uniform elements, Orientation for per-direction values (e.g. TR-type roof window)
    F_f: number | OrientationResponse  // radiation form factor between element and sky (DIN-TS 18599-2 Eq. 90); scalar for uniform elements, Orientation for per-direction values (e.g. TR-type roof)
    beta?: number | OrientationResponse  // inclination from horizontal in degrees; scalar for uniform elements, Orientation for per-direction values (e.g. TR-type roof); must be set before Q_S_calc
    loc_therm: Border // adjacent zone of the thermal boundary
    g?: number  // energy transmittance of glass (g-value)
}


export type BaseEnvelopeElementResponse = EnvelopeElementResponse

export interface BaseEnvelopeResponse {
    roof: BaseEnvelopeElementResponse
    ceiling: BaseEnvelopeElementResponse
    ext_wall: BaseEnvelopeElementResponse
    basem_wall: BaseEnvelopeElementResponse
    ground_wall: BaseEnvelopeElementResponse
    floor: BaseEnvelopeElementResponse
    cellar_ceiling: BaseEnvelopeElementResponse
    window: BaseEnvelopeElementResponse
    roof_window: BaseEnvelopeElementResponse
    door: BaseEnvelopeElementResponse
}

export interface InputHouseDataResponse {
    id: number
    name: string
    iwu_size: string // building type (SFH, MFH, TH, AB)
    iwu_age: string // german construction age export interface (A, B, C, ...)
    attic_heated?: boolean // pitched roof: attic inside thermal envelope
    has_cellar?: boolean // cellar exists (treated as unheated)
    heritage_protected: boolean // listed building, restricts allowed_specs
    part_roof_types: Record<string, RoofType> // part_id -> roof envelope type
    part_storeys: Record<string, number> // part_id -> storey count n_G,i, {} after n_f edit
    allowed_specs?: Record<keyof BaseEnvelopeResponse, MeasureSpec[]> | null // fitting measures per element
    A_living?: number // living area in Square Meter (m^2)
    delta_temp_EMS: number  // difference of temperature due to energy management system in Celsius (C°)
    f_adapt: number // adaptive factor for energy management system
    n_f: number  // number of (heated) floors
    n_hu: number // number of housing units
    n_50?: number // air change rate at a pressure difference of 50 Pascal in per Hour (1/h)
    q_I: number  // internal energy sources in Watt Hours per Square Meter and Day (Wh/(m^2*d))
    q_el_b: number  // daily electricity demand for user applications in Watt Hours per Square Meter and Day (Wh/(m^2*d))
    q_50?: number // area based air permeability at a pressure of 50 Pascal in Cubic Meter per Square Meter and Hour (m^3/(m^2*h))
    U_TB: number // thermal transmittance of thermal bridges in Watt per Square Meter and Kelvin (W/(m^2*K))
    V_e: number  // gross room volume in Cubic Meter (m^3)
    L_char?: number  // characteristic length of building in Meter (m)
    W_char?: number  // characteristic width of building in Meter (m)
    envl: BaseEnvelopeResponse
    h: never // leave out for now
    w: never // leave out for now
}


export interface AvailableRetrofitHouseResponse {
    houses: InputHouseDataResponse[]
    measures_usual: RetrofitDataResponse[]
    measures_advanced: RetrofitDataResponse[]
}

export interface RebuildHouseResponse {
    house: InputHouseDataResponse
    measures_usual: RetrofitDataResponse
    measures_advanced: RetrofitDataResponse
}


export interface RetrofitCostsUserParameters {
    i_con: number
    i_loc: number
    acc: number
    price_heat: number
    price_el: number
    cop: number
    beta_hp: number          // heat pump lifetime (a)
    beta_dh_install: number  // DH installation lifetime, excl. house connection (a)
    beta_dh_connect: number  // house connection lifetime (a)
    f_om_hp: number          // heat pump O&M rate (share of investment per year)
    f_om_dh_install: number  // DH installation O&M rate (share of investment per year)
    f_om_dh_connect: number  // house connection O&M rate (share of investment per year)
    delta: number            // discount rate
}

export interface RetrofitStateSummary {
    Q_outg_year: number
    Q_outg_year_per_sqm: number
    Phi_h_max: number
    Q_el_b_year: number
    Q_el_b_year_per_sqm: number
    hp_install_phi_costs: number
    hp_install_phi_costs_per_sqm: number
    dh_install_phi_costs: number
    dh_install_phi_costs_per_sqm: number
    energy_costs_year_dh: number
    energy_costs_year_hp: number
}

export interface RetrofitMeasureSummary {
    Q_outg_year: number
    Q_outg_year_per_sqm: number
    Phi_h_max: number
    savings_Phi_h_max: number
    hp_install_phi_costs: number
    hp_install_phi_costs_per_sqm: number
    savings_hp_install_phi_costs: number
    dh_install_phi_costs: number
    dh_install_phi_costs_per_sqm: number
    savings_dh_install_phi_costs: number
    costs_total: number
    costs_total_cumulative_no_fix: number
    savings_energy_year: number
    savings_energy_year_per_sqm: number
    savings_total_energy_per_cent: number
    eff_savings_per_euro: number | null
    energy_costs_year_dh: number
    energy_costs_year_hp: number
    amortization_dh: number | null
    amortization_hp: number | null
    amortization_cumulative_no_fix_dh: number | null
    amortization_cumulative_no_fix_hp: number | null
    savings_energy_costs_year_dh: number
    savings_energy_costs_year_hp: number
}

export interface RetrofitInstallCosts {
    dh_install: number | null
    dh_connect: number | null
    hp_install: number | null
}

export interface RetrofitFixCosts {
    archi: number  // architect/planning costs (€)
    cons: number   // energy consulting costs (€)
    scaff: number  // scaffolding costs (€)
    total: number  // sum of fix costs (€)
}

export interface HeatSupplyAnnualCosts {
    capital: number  // annuity of installation investment, net (€/a)
    om: number       // operation and maintenance, net (€/a)
    energy: number   // energy costs, net (€/a)
    total: number    // capital + om + energy, net (€/a)
}

export interface RetrofitAnnualCosts {
    hp: HeatSupplyAnnualCosts  // heat pump supply
    dh: HeatSupplyAnnualCosts  // district heating supply incl. house connection
}

// null for elements without area
export interface RetrofitEnvelopeResponse {
    roof: RetrofitMeasureSummary | null
    ceiling: RetrofitMeasureSummary | null
    ext_wall: RetrofitMeasureSummary | null
    basem_wall: RetrofitMeasureSummary | null
    ground_wall: RetrofitMeasureSummary | null
    floor: RetrofitMeasureSummary | null
    cellar_ceiling: RetrofitMeasureSummary | null
    window: RetrofitMeasureSummary | null
    roof_window: RetrofitMeasureSummary | null
    door: RetrofitMeasureSummary | null
}

export interface ElementTransmission {
    U: number      // thermal transmittance (W/(m²·K))
    H_T: number    // f_incl_area · U · F_X (W/K)
    share: number  // H_T / H_T_FX of the same state
}

export interface EnvelopeTransmission {
    envl: Record<keyof BaseEnvelopeResponse, ElementTransmission | null>  // null without area
    H_T_FX: number    // transmission loss incl. thermal bridges (W/K)
    H_T_TB: number    // thermal bridge loss (W/K)
    U_TB: number      // thermal bridge surcharge (W/(m²·K))
    share_TB: number  // H_T_TB / H_T_FX
}

export interface RetrofitTransmission {
    old: EnvelopeTransmission  // pre_applied state
    new: EnvelopeTransmission  // pre_applied plus to_apply
}

export interface CleanRetrofitOutput {
    id: number
    name: string | null
    old: RetrofitStateSummary
    new: RetrofitMeasureSummary
    envl: RetrofitEnvelopeResponse
    heating: RetrofitMeasureSummary
    fix: RetrofitFixCosts
    costs_total_incl_fix: number
    install_costs: RetrofitInstallCosts
    annual_costs_old: RetrofitAnnualCosts
    annual_costs_new: RetrofitAnnualCosts
    annual_costs_savings: RetrofitAnnualCosts
    transmission: RetrofitTransmission
}

export interface RetrofitSolutionResponse {
    result: CleanRetrofitOutput
}


////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////
//// Scenario Model:

// TODO: When we later add new quarters to model and calculate for, we need to add quarterIds from ScopeContext here

////////////////////////////////////////////////////////////
// Requests

export interface NetworkCosts {
    cable: number       // new backbone cable cost (M€/(km·parallel))
    cable_hc: number    // new house connection cable cost (M€/(km·parallel))
    elec: number        // electricity price (M€/GWh)
    heat: number        // district heating price (M€/GWh)
    trafo: number       // transformer upgrade cost (M€/MW)
    lshp: number        // large-scale heat pump installation cost (M€/MW_th)
    lshp_fix: number    // large-scale heat pump fixed cost (M€, once if any expansion)
    hp: number          // heat pump installation cost (M€/MW)
    dh: number          // DH connection cost (M€/MW)
}

export type DNEdgeRole = 'backbone' | 'cluster' | 'source'

// DN class role for pipe sizing before the flow is known — 'reference' supplies the pipe's
// physical data (diameter, cost, ...), 'reference_flow' just bounds q permissively so it can't
// shape the topology. Roles: backbone, cluster (house connection), source (plant link)
export interface DNReference {
    reference: string
    reference_flow: string
}

// entry of the DN pipe catalog (network_constants.py DN_CATALOG_BACKBONE/DN_CATALOG_CLUSTER)
export interface DNCatalogEntry {
    name: string
    diameter_m: number
    roughness_mm: number
    u_w_per_mk: number      // thermal transmittance (W/(m·K))
    maxv_m_per_s: number    // max flow velocity (m/s)
    cost_eur_per_m: number
    service_connection?: number  // house-connection classes only: fixed service connection cost (€)
}

export interface DNCatalog {
    backbone: DNCatalogEntry[]
    cluster: DNCatalogEntry[]
}

export interface DNCatalogResponse {
    result: DNCatalog
}

export interface NetworkBeta {
    cable: number       // economic lifetime of cables (a)
    pipe: number        // economic lifetime of DH pipes (a)
    trafo: number       // economic lifetime of transformers (a)
    lshp: number        // economic lifetime of large-scale heat pump (a)
    hp: number          // economic lifetime of heat pumps (a)
    dh_install: number  // economic lifetime of DH building-side installation (a)
    retrofit: number    // economic lifetime of retrofit measures (a)
}

// O&M rates as a fraction of CAPEX per year
export interface NetworkOM {
    cable: number
    pipe: number
    trafo: number
    lshp: number        // large-scale heat pump
    hp: number
    dh_install: number
    retrofit: number
}

export interface BaseNetworkParams {
    par_max_e: number       // max additional parallel electric cables per edge
    u_max: number           // max voltage at injection nodes (V)
    u_min_inj: number       // min voltage at injection nodes — transformer tap regulation band (V)
    u_min: number           // min voltage at demand/interior nodes (V)
    u_mean: number          // nominal voltage (V)
    elec_coef: number       // √3 for three-phase power
    WtoMW: number           // unit conversion W → MW
    pow_fac_e: number       // electric power factor
    mu_e: number            // electric simultaneity factor
    cop: number             // coefficient of performance (building heat pump)
    cop_dh: number          // coefficient of performance (central DH heat source)
    load_max_trafo: number  // max transformer load ratio
    par_max_dh: number      // max additional parallel DH pipes per edge
    p_max: number           // max DH supply pressure (bar)
    p_min: number           // min DH supply pressure (bar)
    p_inj: number           // DH injection pressure (bar)
    p_ret: number           // DH return pressure (bar)
    bar_to_Pa: number       // unit conversion bar → Pa
    T_max: number           // max DH supply temperature (°C)
    T_ret: number           // DH return temperature (°C)
    T_ext: number           // external reference temperature (°C)
    pow_fac_dh: number      // DH power factor
    mu_dh: number           // DH simultaneity factor
    rho: number             // DH fluid density (kg/m³)
    c_p: number             // DH fluid specific heat capacity (J/(kg·K))
    zeta: number            // DH pipe local loss coefficient
    nu_dh: number           // DH fluid kinematic viscosity (m²/s)
    eta_pump: number        // DH circulation pump efficiency (hydraulic/electric)
    delta_p_min: number     // min differential pressure at DH demand nodes (bar)
    g: number               // gravitational acceleration (m/s²)
    delta: number           // discount rate for annuity calculation
    hc_cost_by_length: boolean  // true → house connections priced per metre, else per building
}


export type NetworkParams = BaseNetworkParams & {
    costs: NetworkCosts
    beta: NetworkBeta
    f_OM: NetworkOM
    dn_reference: Record<DNEdgeRole, DNReference>  // DN references per edge role
}

export interface NetworkParamsResponse {
    result: NetworkParams
}

export interface ClusterUserInput {
    id: number                          // cluster vertex id (matches CleanClusterInput.id)
    t?: HeatTechnologyType              // fix heat technology mix (dh, hp in [0,1]); undefined = optimize
    x_retro_fix?: number                // fix retrofit progress to this exact value in [0, 1]; undefined = optimize
    x_retro_lb?: number                 // lower bound on retrofit progress in [0, 1]
    x_retro_ub?: number                 // upper bound on retrofit progress in [0, 1]
}

export interface ProviderUserInput {
    id: number            // transformer node ID (matches CleanProviderInput.id, not the synthetic source ID)
    injection_elec: boolean  // false = disable electricity injection at this provider (default true)
    injection_dh: boolean    // false = disable district heating injection at this provider (default true)
}

export interface InputUserNetwork {
    // global constraints — used as the default wherever no per-cluster override is set
    t?: HeatTechnologyType
    x_retro_lb: number
    x_retro_ub: number
    // per-cluster constraints — take precedence over the global default when set for that cluster
    cluster: ClusterUserInput[]
    // per-provider injection enable/disable (keyed by transformer node ID)
    provider: ProviderUserInput[]
}

// scenario only                    -> stored solution from the backend pipeline (the only option when locked)
// scenario + param/ifs/save        -> that fixed scenario solved freshly, as defined in opt (user_input ignored)
// no scenario                      -> custom scenario from user_input
export interface ScenarioSolveRequest {
    scenario?: PrecomputedScenario // fixed scenario, undefined -> custom
    param?: NetworkParams         // undefined -> opt-backend falls back to DEFAULT_NETWORK_PARAMS
    user_input?: InputUserNetwork // custom only, undefined -> no per-cluster/global constraints
    ifs?: boolean                 // true -> two-phase nonlinear solve instead of the default linearized model
    save_solution?: boolean       // true -> write solution txt files to debug/simple or debug/ifs
}

// Scenarios solved once by the backend pipeline with default params and stored in the DB
export type PrecomputedScenario = "optimal" | "hp" | "dh" | "mixed"

// Quarter outline from the backend pipeline, WGS84 [lon, lat]. Merged quarters can be disconnected (MultiPolygon).
export type QuarterBoundary =
    | { type: "Polygon", coordinates: [number, number][][] }
    | { type: "MultiPolygon", coordinates: [number, number][][][] }

export interface QuarterInfo {
    quarter_id: string
    name: string | null                // display name, null -> show the quarter_id
    boundary: QuarterBoundary | null   // null for runs stored before the outlines existed
    served: boolean                    // has stored opt data, i.e. can be entered
}

export interface QuarterListResponse {
    result: {
        quarters: QuarterInfo[]
        default_quarter_id: string | null   // where the overview starts: Stadelhofen_Custom, else the first one
    }
}

// Deployment features of the opt-backend, the UI adapts to these
export interface FeatureFlags {
    scenario_lock: boolean        // true -> only precomputed scenarios, custom solves are refused (main deployment)
}

export interface FeatureFlagsResponse {
    result: FeatureFlags
}


////////////////////////////////////////////////////////////
// Responses


// TODO: combine these and make sure the status is always returned even on success, so we can quickly show in the UI
export interface ScenarioSolveResponse {
    result: ScenarioNetworkOutput
}

// Raw wire shape of /model/custom_result: result is null + status holds the solver's termination (e.g. "infeasible")
export interface ScenarioSolveRawResponse {
    result: ScenarioNetworkOutput | null
    status?: string
}


//////////////////////////////
// Basic Interfaces for the nested Result structure

export interface HeatTechnologyType {
    dh: number // district heating
    hp: number // heat pump
}

export interface EnergyCarrierType {
    elec: number // electricity
    dh: number  // district heating
}

export interface ProviderCosts {
    trafo: number   // absolute transformer upgrade investment (M€)
    pump: number    // absolute DH pump installation investment (M€)
}

export interface FlowDirectionType {
    f_in: number
    f_out: number
}

// direction in district heating network (two pipes per edge needed for supply and return)
export interface DirectionDHType {
    h_supply: number | FlowDirectionType
    h_return: number | FlowDirectionType
}

//////////////////////////////
// Costs

export interface EdgeCosts {
    cable: number   // absolute electric cable investment (M€)
    pipe: number    // absolute DH pipe investment (M€)
}

export interface OutputCosts {
    elec: number            // annual costs for electricity (Mio €/a)
    heat: number            // annual costs for district heating energy (Mio €/a)
    trafo: number           // investment costs for transformer upgrades (Mio €)
    lshp: number            // investment costs for large-scale heat pump installation (Mio €)
    pump_op: number         // annual electricity costs of the DH circulation pump (Mio €/a)
    cable: number           // investment costs for new backbone electric cables (Mio €)
    cable_hc: number        // investment costs for electric house connections (Mio €)
    hp: number              // investment costs for heat pump installation (Mio €)
    dh_install: number      // investment costs for DH building-side installation (Mio €)
    dh_connect: number      // investment costs for DH street connections per cluster (Mio €)
    pipe: number            // investment costs for new backbone DH pipes (Mio €)
    retrofit: number        // annualized variable renovation investment (Mio €)
    retrofit_fix: number    // annualized fixed renovation costs (Mio €)
    total: number           // total costs (Mio €/a)
}

export interface ClusterCosts {
    elec: number         // annual electricity costs (M€/a)
    heat: number         // annual district heating costs (M€/a)
    hp: number           // HP installation investment (M€)
    dh_install: number   // DH building-side installation investment (M€)
    dh_connect: number   // DH street connection investment (M€)
    cable_hc: number     // electric house connection investment (M€)
    retrofit: number     // variable renovation investment (M€)
    retrofit_fix: number // fixed renovation costs (M€)
    total_opex: number   // total annual operating costs: elec + heat (M€/a)
    total_capex: number  // total capital investment: hp + dh_install + dh_connect + cable_hc + retrofit + retrofit_fix (M€)
}

export interface BaseScenarioBuilding {
    id: number                    // MergedBuildingData.id
    cluster_id: number            // cluster vertex ID
}


//////////////////////////////
// Combined Types

export interface ScenarioClusterOutput {  // CleanClusterOutput
    id: number                   // cluster vertex ID (matches OutputNetworkVertex.id)
    name?: string
    t: HeatTechnologyType        // installed heat technology: t.dh, t.hp in [0, 1]
    cload: EnergyCarrierType     // peak load by carrier (MW)
    cconspt: EnergyCarrierType   // annual consumption by carrier (GWh/a)
    x_retro: number              // effective renovation progress in [0, 1]: x_retro or x_retro1 + x_retro2
    costs: ClusterCosts
}

export interface BuildingMeasure {
    key: string             // envelope element key: 'roof', 'window', 'ext_wall', 'floor', ...
    applied: number         // fraction applied in [0, 1]: 1.0 = fully applied, < 1 = partial at budget boundary
    cost: number            // investment attributed to this measure (€)
    savings_kwh_pa: number  // heat consumption savings (kWh/a)
}

export interface ScenarioBuildingOutput extends BaseScenarioBuilding { // CleanBuildingOutput
    x_retro_b: number             // per-building renovation progress in [0, 1]: applied_cost / total_variable_cost
    A_NFA: number                 // net floor area (DIN V 18599 reference area) in m²
    conspt_h_kwh_pa: number       // remaining heat consumption after applied measures (kWh/a)
    conspt_h_kwh_per_sqm: number  // remaining heat consumption per m² A_NFA after applied measures (kWh/m²/a)
    conspt_dh_kwh_pa: number      // district heating demand: t_dh * remaining heat consumption (kWh/a)
    conspt_e0_kwh_pa: number      // baseline electricity (kWh/a) — user applications only, not affected by retrofit
    conspt_e_kwh_pa: number       // total electricity (kWh/a) — user applications + HP share (remaining_q * t_hp / COP)
    el_cost: number               // annual electricity cost (€/a): conspt_e_kwh_pa * costs.elec [€/kWh]
    h_cost: number                // annual district heating cost (€/a): conspt_dh_kwh_pa * costs.heat [€/kWh]
    retrofit_cost: number         // sum of applied measure costs (€)
    retrofit_fix_cost: number     // fixed renovation costs if any measure applied, else 0.0 (€)
    hp_cost: number               // HP installation cost attributed to this building (€)
    dh_cost: number               // DH connection cost for this building (€)
    measures: BuildingMeasure[]   // applied renovation measures, sorted by merit-order efficiency
}

export interface ProviderCosts {
    trafo: number   // absolute transformer upgrade investment (M€)
    lshp: number    // absolute large-scale heat pump investment (M€)
    pump_op: number // annual electricity costs of the DH circulation pump (M€/a)
}

export interface ScenarioProviderOutput { //CleanProviderOutput
    id: number                       // provider/transformer node ID (not the synthetic source ID)
    name?: string
    injection_elec: boolean
    injection_dh: boolean
    injload: EnergyCarrierType     // injection peak capacity (MW)
    costs: ProviderCosts
    U?: number                     // voltage at provider node (kV)
    p?: DirectionDHType            // DH pressure at provider node (bar)
    T?: DirectionDHType            // DH temperature at provider node (°C)
}


export interface ScenarioEdgeOutput { // CleanEdgeOutput
    id: number
    name?: string
    epar: EnergyCarrierType        // parallel cables (elec) / pipes (dh)
    costs: EdgeCosts
    q: DirectionDHType              // volumetric flow per single pipe (m³/s), signed by edge direction
    v?: DirectionDHType             // flow velocity (m/s), only from the MIQCP phase (nonlinear solve)
    cluster_id?: number            // set for cluster (house connection) edges, undefined for backbone
    selected_dn_class?: string     // selected DN class for backbone DH edges (diameter_selection mode)
}

export interface ScenarioNetworkOutput { //CleanNetworkOutput
    id: number
    name?: string
    costs: OutputCosts             // total network costs from optimizer
    injconspt: EnergyCarrierType   // total injected energy for the whole network (GWh/a)
    t: HeatTechnologyType          // consumer-weighted heat technology share across all clusters
    x_retro: number                // budget-weighted average retrofit progress across all clusters in [0, 1]
    clusters: ScenarioClusterOutput[]
    buildings: ScenarioBuildingOutput[]
    providers: ScenarioProviderOutput[]
    edges: ScenarioEdgeOutput[]
}

//////////////////////////////
// Scenario input types, not to be confused with the parameters to change a scenario, these are under requests!
// (reuses some of the output interfaces)

export interface ScenarioClusterInput { // CleanClusterInput
    id: number                        // cluster vertex id (matches CleanClusterOutput.id)
    name?: string                     // cluster name, e.g. "<provider_name>_cluster"
    conspt_h_gwh_pa: number           // baseline heat energy demand (GWh/a)
    conspt_e_gwh_pa: number           // baseline electricity energy demand (GWh/a)
    load_h_mw: number                 // baseline heat power demand, peak load (MW)
    load_e_mw: number                 // baseline electric power demand, peak load (MW)
    consumers_per_cluster: number     // number of consumer nodes in this cluster
    retrofit_x_max: number            // maximum renovation investment for the cluster (M€) — upper bound for x_retro
    retrofit_fix_cost_total: number   // sum of all building fixed retrofit costs in cluster (M€)
    hp_cost_baseline: number          // HP install cost at x_retro=0 (M€), equals hp_cost_fn_linear[1]
    dh_cost_baseline: number          // DH install cost at x_retro=0 (M€), equals dh_cost_fn_linear[1]
    dh_connect_total: number          // n_consumers * C^{DH,install} global param (M€)
}

export interface ScenarioBuildingInput extends BaseScenarioBuilding { // CleanBuildingInput
    name?: string                     // building name
    A_NFA: number                     // net floor area (DIN V 18599 reference area) in m²
    conspt_h_kwh_pa: number           // baseline heat consumption before renovation (kWh/a)
    conspt_h_kwh_per_sqm: number      // baseline heat consumption per m² A_NFA, before renovation (kWh/m²/a)
    conspt_e0_kwh_pa: number          // baseline electricity demand for user applications only, no HP (kWh/a)
    Phi_h_max: number                 // maximal heating load, baseline before renovation (W)
    retrofit_cost_total: number       // total variable renovation cost, before any budget cutoff (€)
    retrofit_fix_cost: number         // fixed renovation costs (€)
    retrofit_savings_kwh_pa: number   // maximum achievable heat consumption savings (kWh/a)
    hp_install_cost: number           // HP installation cost, baseline before renovation (€)
    dh_install_cost?: number          // DH install cost, load-based (Phi_h_max), baseline (€)
    dh_connect_cost?: number          // C^{DH,install} global param converted to €/house
}

export interface ScenarioProviderInput { // CleanProviderInput
    id: number                       // provider/transformer node ID (not the synthetic source ID)
    name?: string
    source: boolean                  // true if this provider has an injection source node
    injection_elec: boolean
    injection_dh: boolean
}

export interface ScenarioEdgeInput { // CleanEdgeInput
    id: number
    name?: string
    epar: EnergyCarrierType   // existing parallel cables (elec) / pipes (dh)
    length_km: number
    cluster_id?: number      // set for cluster (house connection) edges, undefined for backbone
}

export interface ScenarioNetworkInputSummary { // CleanNetworkInputSummary
    n_consumers: number             // total number of consumers across all clusters
    load: EnergyCarrierType         // total baseline peak load by carrier: elec (MW), dh = heat (MW)
    conspt: EnergyCarrierType       // total baseline annual consumption by carrier (GWh/a)
    retrofit_cost_total: number     // total variable renovation investment budget across all buildings (M€)
    retrofit_fix_cost_total: number // total fixed renovation costs across all buildings (M€)
    hp_cost_total: number           // total baseline HP installation cost across all buildings (M€)
    dh_cost_total: number           // total baseline DH installation cost across all buildings (M€)
    dh_connect_total: number        // total DH house connection costs across all clusters (M€)
}

export interface ScenarioNetworkInput { // CleanNetworkInput
    id: number
    name?: string
    summary: ScenarioNetworkInputSummary
    clusters: ScenarioClusterInput[]
    buildings: ScenarioBuildingInput[]
    providers: ScenarioProviderInput[]
    edges: ScenarioEdgeInput[]
}

export interface ScenarioNetworkInputResponse { // CleanNetworkInputResponse
    result: ScenarioNetworkInput
}

//////////////////////////////
// Simplified street network of the quarter, matched onto the energy-network connections and initial building and plot ids

export interface StreetNode {
    node_id: number
    coord: [number, number]
    degree: number // degree within this simplified network, not the raw street network
}

export interface StreetEdge {
    edge_id: number
    node_ids: [number, number]
    kind: "provider_provider" | "house_provider"
}

export interface StreetNetwork {
    nodes: StreetNode[]                        // only nodes touched by the edges below
    edges: StreetEdge[]                        // only street edges actually used
    provider_to_street_node: Record<number, number> // provider grid node id -> street node id
    building_to_street_node: Record<number, number> // building id -> house street node id
    network_edge_segments: Record<number, number[]> // network edge id (CleanEdgeInput/CleanEdgeOutput) -> [street_edge_id, ...]
    hc_segments: Record<number, Record<number, number[]>> // network edge id (house connection edge, CleanEdgeInput/CleanEdgeOutput) -> {building_id: [street_edge_id, ...]}, ordered provider->house
}

export interface CleanStreetNetworkResponse {
    result: StreetNetwork
}

// maps the merged buildings from the scenario solutions to their original building and plot ids
export interface MergedBuildingLookup {
    [merged_building_id: string]: {
        ids_merged: number[],
        id_plot: number
    }
}

export interface IndexedStreetNodeData {
    [id: string]: StreetNode
}

export interface IndexedStreetEdgeData {
    [id: string]: StreetEdge
}

export interface BuildingToStreetNodeLookup {
    [clean_building_id: number]: number
}