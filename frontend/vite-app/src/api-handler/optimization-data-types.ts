//////////////////////////////////////////////////////////////////////////////////////////////
//// Retrofit Model:

// Requests

export interface ExistingResultRequest {
    id: number
}

// Retrofit measure data types (mirror of backend RetrofitData / RetrofitEnvelopeElement)

export interface RetrofitEnvelopeElementRequest {
    lam?: number | null        // thermal conductivity of insulation (W/(m·K))
    d?: number | null          // thickness of insulation (m)
    U?: number | null          // thermal transmittance target (W/(m²·K))
    g?: number | null          // energy transmittance of glass (g-value)
    f_incl: number             // inclination correction factor
    loc_ins: string            // insulation placement: "ext" | "int" | "alt"
    spec?: string | null       // individual specification
}

export interface RetrofitEnvelopeRequest {
    roof: RetrofitEnvelopeElementRequest
    ext_wall: RetrofitEnvelopeElementRequest
    basem_wall: RetrofitEnvelopeElementRequest
    floor: RetrofitEnvelopeElementRequest
    window: RetrofitEnvelopeElementRequest
    roof_window: RetrofitEnvelopeElementRequest
    door: RetrofitEnvelopeElementRequest
}

export interface EnvelopeBooleanFlags {
    roof: boolean
    ext_wall: boolean
    basem_wall: boolean
    floor: boolean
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

export interface EnvelopeElementResponse {
    A: SurfaceAreaResponse
    U: number // thermal transmittance in Watt per Square Meter and Kelvin (W/(m^2*K))
    F_X: number // temperature correction factor
    F_X_time?: number // temperature correction factor for time constant (only used for EFH_Stoch)
    f_incl: number | OrientationResponse  // inclination correction factor for transparent elements (f_neig, DIN-TS 18599-2 Table 7); scalar for uniform elements, Orientation for per-direction values (e.g. TR-type roof window)
    F_f: number | OrientationResponse  // radiation form factor between element and sky (DIN-TS 18599-2 Eq. 90); scalar for uniform elements, Orientation for per-direction values (e.g. TR-type roof)
    beta?: number | OrientationResponse  // inclination from horizontal in degrees; scalar for uniform elements, Orientation for per-direction values (e.g. TR-type roof); must be set before Q_S_calc
    loc_therm: string // thermal boundary location: "ext" = exterior air, "int" = adjacent unheated zone, "ground" = ground contact
    g?: number  // energy transmittance of glass (g-value)
}


export interface BaseEnvelopeElementResponse extends EnvelopeElementResponse {}

export interface BaseEnvelopeResponse {
    roof: BaseEnvelopeElementResponse
    ext_wall: BaseEnvelopeElementResponse
    basem_wall: BaseEnvelopeElementResponse
    floor: BaseEnvelopeElementResponse
    window: BaseEnvelopeElementResponse
    roof_window: BaseEnvelopeElementResponse
    door: BaseEnvelopeElementResponse
}

export interface InputHouseDataResponse {
    id: number
    name: string
    iwu_size: string // german building type (EFH, MFH, RH, HH, ...)
    iwu_age: string // german construction age class (A, B, C, ...)
    A_living?: number // living area in Square Meter (m^2)
    delta_temp_EMS: number  // difference of temperature due to energy management system in Celsius (C°)
    f_adapt: number // adaptive factor for energy management system
    h_room: number  // height of room in Meter (m)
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



export interface RetrofitCostsUserParameters {
    i_con: number
    i_loc: number
    acc: number
    price_heat: number
    price_el: number
    cop: number
}

export interface RetrofitStateSummary {
    Q_outg_year: number
    Q_outg_year_per_sqm: number
    Phi_h_max: number
    Q_el_b_year: number
    Q_el_b_year_per_sqm: number
    hp_install_phi_costs: number
    hp_install_phi_costs_per_sqm: number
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
    costs_total: number
    costs_total_cumulative_no_fix: number
    savings_energy_year: number
    savings_energy_year_per_sqm: number
    savings_total_energy_per_cent: number
    eff_savings_per_euro: number | null
    energy_costs_year_dh: number
    energy_costs_year_hp: number
    amortization_dh: number
    amortization_hp: number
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

export interface RetrofitEnvelopeResponse {
    roof: RetrofitMeasureSummary
    ext_wall: RetrofitMeasureSummary
    basem_wall: RetrofitMeasureSummary
    floor: RetrofitMeasureSummary
    window: RetrofitMeasureSummary
    roof_window: RetrofitMeasureSummary
    door: RetrofitMeasureSummary
}

export interface CleanRetrofitCostType {
    id: number
    name: string | null
    old: RetrofitStateSummary
    new: RetrofitMeasureSummary
    envl: RetrofitEnvelopeResponse
    heating: RetrofitMeasureSummary
    fix: RetrofitMeasureSummary
    install_costs: RetrofitInstallCosts
}

export interface RetrofitSolutionResponse {
    result: CleanRetrofitCostType
}


//////////////////////////////////////////////////////////////////////////////////////////////
//// Grid Model:

// Requests


// Responses

export interface HeatTechnologyType {
    dh: number // district heating
    hp: number // heat pump
}

// energy types
export interface EnergyType {
    elec: number // electricity
    heat: number // heat
}

// energy carriers
export interface EnergyCarrierType {
    elec: number // electricity
    dh: number // district heating
}

// flow directions on edge
export interface FlowDirectionType {
    f_in: number
    f_out: number
}

// direction in district heating network (two pipes per edge needed for supply and return)
export interface DirectionDHType {
    h_supply: number | FlowDirectionType
    h_return: number | FlowDirectionType
}

// Classes for network

export interface OutputNetworkVertex {
    id: number
    name: string | null
    U: number// voltage in Volt (V)
    p: DirectionDHType// pressure in district heating pipe in Bar (bar)
    t: HeatTechnologyType// heat technology installed at node
    rload: EnergyType// power demand by energy type after renovation in Megawatt (MW)
    cload: EnergyCarrierType// power demand by energy carrier in Megawatt (MW)
    injload: EnergyCarrierType// injection capacity at source node in Megawatt (MW)
    rconspt: EnergyType// energy demand by energy type after renovation in Gigawatt-hour per year (GWh/a)
    cconspt: EnergyCarrierType// energy demand by energy carrier in Gigawatt-hour per year (GWh/a)
    injconspt: EnergyCarrierType// injected energy at source node in Gigawatt-hour per year (GWh/a)
    injload_p: number// power for pump (district heating) at source node in Megawatt (MW)
    injload_T: number// power for water heating (district heating) at source node in Megawatt (MW)
}

export interface OutputNetworkEdge {
    id: number
    name: string | null
    epar: EnergyCarrierType// number of parallel cables/pipes
    P_e: FlowDirectionType// electric power in Megawatt (MW)
    P_dh: DirectionDHType// thermal power in Megawatt (MW)
    pbar: DirectionDHType// pressure difference in Bar (bar)
    T: DirectionDHType// temperature in district heating pipe in Degree Celsius (°C)
    v: DirectionDHType// flow velocity in district heating pipes in Meter per Second (m/s)
}

export interface OutputCosts {
    elec: number // annual costs for electricity in a Million Euro per year (Mio €/a)
    heat: number // annual costs for heat in a Million Euro per year (Mio €/a)
    inj: number // total costs for upgrading transformer station/district heating at feed-in node in a Million Euro (Mio €)
    cable: number // total costs for new electric cables in a Million Euro (Mio €)
    tec: number // total costs for installation of heat technologies in a Million Euro (Mio €)
    pipe: number // total costs for new district heating pipes in a Million Euro (Mio €)
    total: number // annual total costs in a Million Euro per year (Mio €/a)
}

export interface OutputGridNetworkResponse {
    id: number
    name: string | null
    costs: OutputCosts
    vertices: OutputNetworkVertex[]
    edges: OutputNetworkEdge[]
}


export interface ClusterToSolutionResponse {
    [cluster_id: string]: { // due to how JSON is converted the key will probably be a string adn will be coerced!
        "nodes": number[]
        "edges": number[]
    }
}


















