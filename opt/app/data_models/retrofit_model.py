from pydantic import BaseModel
from typing import Optional, Union, Generic, TypeVar

T = TypeVar('T')

class RetrofitParameters(BaseModel):
    alpha: float  # absorption coefficient for solar radiation (opaque surfaces)
    a_0: float  # numerical parameter for performance ratio
    beta_h_lim: float  # minimum utilisation of the heating system
    C_eff_light: float  # effective heat capacity of a building zone
    c_pa_vol: float # product of specific heat capacity and density of air in Watt Hours per Cubic Meter and Kelvin ((Wh/(m^3*K)))
    delta_temp_er: float  # difference between the external air temperature and sky temperature in Kelvin (K)
    delta_temp_iRH: float  # temperature difference for reduced heating operation in Kelvin (K)
    d_op_a: float # yearly operating days in Days (d)
    e: float  # volume flow coefficient
    f_ATD: float  # factor for air transfer device
    f_con: float  # loss factor for connection between domestic hot water generator and storage
    f_tap: float  # tapping loss correction factor (f_Zapf, DIN-TS 18599-8 Table 8)
    F_g: float  # glass area

    f_L_WE: float # factor for reduced heating on weekends
    F_S: float  # shading coefficient
    F_V: float  # dirt depreciation factor
    F_W: float  # correction factor to account for oblique incidence of solar radiation
    h_r: float  # external radiative heat transfer coefficient in Watt per Square Meter and Kelvin (W/(m^2*K))
    n_use: float # minimal air change rate during using hours in per Hour (1/h)
    n_win_min: float  # minimal air change rate for window airing in per Hour (1/h)
    R_se: float  # exterior thermal resistance in Square Meter and Kelvin per Watt ((m^2*K)/W)
    tau_0: float  # numerical parameter for performance ratio
    temp_C: float  # temperature of cold water in Celsius (°C)
    temp_e_min: float  # minial exterior temperature in Celsius (°C)
    temp_i_heated: float  # average temperature in heated zone in Celsius (°C)
    temp_i_h_min: float  # minimal temperature for heating in Celsius (°C)
    temp_i_h_targ: float  # internal set-point temperature for heating in Celsius (°C)
    temp_i_unheated: float  # average temperature in unheated zone in Celsius (°C)
    temp_RH_lim: float  # lower limit for temperature during reduced heating operation in Celsius (°C)
    temp_s_av: float  # average temperature for domestic hot water storage in Celsius (°C)
    temp_w_av: float  # average temperature for domestic hot water distribution with circulation in Celsius (°C)
    t_use: float # time period of use in Hours (h)

class Orientation(BaseModel):
    horizontal: dict[str, float] | float = 0.0
    south: dict[str, float] | float = 0.0
    southeast: dict[str, float] | float = 0.0
    southwest: dict[str, float] | float = 0.0
    east: dict[str, float] | float = 0.0
    west: dict[str, float] | float = 0.0
    northwest: dict[str, float] | float = 0.0
    northeast: dict[str, float] | float = 0.0
    north: dict[str, float] | float = 0.0

class Months(BaseModel):
    Jan: float | Orientation
    Feb: float | Orientation
    Mar: float | Orientation
    Apr: float | Orientation
    May: float | Orientation
    Jun: float | Orientation
    Jul: float | Orientation
    Aug: float | Orientation
    Sep: float | Orientation
    Oct: float | Orientation
    Nov: float | Orientation
    Dec: float | Orientation


class MonthsData(BaseModel):
    temp: Months # average temperature per month in °C
    days: Months # days per month


class SurfaceArea(BaseModel):
    total: float # total area of surface in Square Meter (m^2)
    av: Optional[float] = None # average surface area (e.g. of windows) in Square Meter (m^2)
    share: Optional[float] = None # percentage of surface area (e.g. window) relative to total area (e.g. exterior wall)
    orientation: Optional[Orientation] = None # area of surface depending on orientation in Square Meter (m^2)

class EnvelopeElement(BaseModel):
    A: SurfaceArea
    U: float # thermal transmittance in Watt per Square Meter and Kelvin (W/(m^2*K))
    F_X: float # temperature correction factor
    F_X_time: Optional[float] = None # temperature correction factor for time constant (only used for EFH_Stoch)
    f_incl: float | Orientation = 1.0  # inclination correction factor for transparent elements (f_neig, DIN-TS 18599-2 Table 7); scalar for uniform elements, Orientation for per-direction values (e.g. TR-type roof window)
    F_f: float | Orientation = 0.5  # radiation form factor between element and sky (DIN-TS 18599-2 Eq. 90); scalar for uniform elements, Orientation for per-direction values (e.g. TR-type roof)
    beta: Optional[float | Orientation] = None  # inclination from horizontal in degrees; scalar for uniform elements, Orientation for per-direction values (e.g. TR-type roof); must be set before Q_S_calc
    loc_therm: str = "ext"  # thermal boundary location: "ext" = exterior air, "int" = adjacent unheated zone, "ground" = ground contact
    g: Optional[float] = None  # energy transmittance of glass (g-value)

class EnvelopeElementWithSolar(EnvelopeElement):
    g_eff: Optional[float] = None # effective energy transmittance of glass (g-value)
    Q_S_opak_sink: Optional[Months] = None  # solar heat losses from opaque surfaces in Kilowatt Hours (kWh)
    Q_S_opak_source: Optional[Months] = None  # solar heat gains from opaque surfaces in Kilowatt Hours (kWh)

class RetrofitEnvelopeElement(BaseModel):
    lam: Optional[float] = None  # thermal conductivity of insulation in Watt per Meter and Kelvin (W/(m*K))
    d: Optional[float] = None  # thickness of thermal insulation in Meter (m)
    U: Optional[float] = None   # thermal transmittance in Watt per Square Meter and Kelvin (W/(m^2*K))
    g: Optional[float] = None  # energy transmittance of glass (g-value)
    f_incl: float | Orientation = 1.0  # inclination correction factor after retrofit (f_neig, DIN-TS 18599-2 Table 7); use triple glazing values for roof_window
    loc_ins: str  # insulation placement: "ext" = exterior, "int" = interior, "alt" = replacement (windows/doors)
    spec: Optional[str] = None # individual specification of insulation

class RetrofitCostsType(BaseModel):
    costs: float # costs for renovation of full area of element type in Euro (€)
    costs_per_sqm: float  # costs for renovation of element type in Euro per Square Meter (€/m^2)

class RetrofitCostFunctionBaseType(BaseModel):
    Q_outg_year: float # total generator output (energy needed for heating and hot water) per Year in Kilowatt Hours (kWh)
    Q_outg_year_per_sqm: float # total generator output (energy needed for heating and hot water) per Year and Square Meter in Kilowatt Hours (kWh/m^2)
    Phi_h_max: float # maximal heating load (DIN/TS 18599-2 Annex B) in Watt (W)
    savings_Phi_h_max: float # reduction in maximal heating load compared to previous merit-order step in Watt (W)
    savings_energy_year: float # saved energy needed for heating and hot water per Year in Kilowatt Hours (kWh)
    savings_energy_year_per_sqm: float # saved energy needed for heating and hot water per Year and Square Meter in Kilowatt Hours  (kWh/m^2)
    costs_per_sqm: float # costs of measure per Square Meter (€/m^2)
    costs_total: float # total costs for measure (€)
    eff_savings_per_euro: float # effectiveness of measure: saved energy per Euro (kWh/€)
    hp_install_phi_costs: float # heat pump installation costs based on Phi_h_max at this merit-order step (€)
    hp_install_phi_costs_per_sqm: float # heat pump installation costs based on Phi_h_max per sqm (€/m²)
    savings_hp_install_phi_costs: float # reduction in load-based HP installation costs compared to previous merit-order step (€)

class RetrofitCostFunctionFullType(RetrofitCostFunctionBaseType):
    energy_costs_year_dh: float # absolute energy costs per year with district heating (€/a) = Q_outg_year * price_heat
    energy_costs_year_hp: float # absolute energy costs per year with heat pump (€/a) = Q_outg_year * (price_el / cop)
    savings_energy_measure_per_cent: float  # proportion of the measure in the total energy savings in Per Cent (%)
    savings_total_energy_per_cent: float  # proportion of the saved energy compared to total energy of old state in Per Cent (%)
    savings_total_energy_cumulative_per_cent: Optional[float] = None  # proportion of the cumulative saved energy compared to total energy of old state in Per Cent (%)
    savings_energy_costs_year_dh: float  # saved money per year with district heating (€/a) = savings_energy_year * price_heat
    savings_energy_costs_year_hp: float  # saved money per year with heat pump (€/a) = savings_energy_year * (price_el / cop)
    savings_energy_costs_cumulative_year_dh: Optional[float] = None  # cumulative saved money per year with district heating (€/a)
    savings_energy_costs_cumulative_year_hp: Optional[float] = None  # cumulative saved money per year with heat pump (€/a)
    costs_per_sqm_cumulative_with_fix: Optional[float] = None # cumulative costs of measures with fix costs ordered by effectiveness in Euro per Square Meter (€/m^2)
    costs_total_cumulative_with_fix: Optional[float] = None # cumulative costs of measures with fix costs ordered by effectiveness in Euro (€)
    costs_per_sqm_cumulative_no_fix: Optional[float] = None # cumulative costs of measures without fix costs ordered by effectiveness in Euro per Square Meter (€/m^2)
    costs_total_cumulative_no_fix: Optional[float] = None # cumulative costs of measures without fix costs ordered by effectiveness in Euro (€)
    amortization_dh: float  # time for measure to be amortized in Years (a) with district heating
    amortization_hp: float  # time for measure to be amortized in Years (a) with heat pump
    amortization_cumulative_with_fix_dh: Optional[float] = None # time for cumulative measures with fix costs to be amortized (district heating) in Years (a)
    amortization_cumulative_with_fix_hp: Optional[float] = None # time for cumulative measures with fix costs to be amortized (heat pump) in Years (a)
    amortization_cumulative_no_fix_dh: Optional[float] = None # time for cumulative measures without fix costs to be amortized (district heating) in Years (a)
    amortization_cumulative_no_fix_hp: Optional[float] = None # time for cumulative measures without fix costs to be amortized (heat pump) in Years (a)


# parameters for regression of retrofit costs
class RetrofitCostsParametersABType(BaseModel):
    a: float
    b: float
    regr: str # type of regression function "lin" or "exp"
    i_ref: Optional[str] = None # key of reference price index in RetrofitCostsParameters; defaults to i_con_2015

class RetrofitCostsParametersEnvelopeElement(BaseModel):
    ext: dict[str, RetrofitCostsParametersABType] | RetrofitCostsParametersABType | None = None
    int: dict[str, RetrofitCostsParametersABType] | RetrofitCostsParametersABType | None = None
    alt: dict[str, RetrofitCostsParametersABType] | RetrofitCostsParametersABType | None = None

class EnvelopeBase(BaseModel, Generic[T]):
    roof: T
    ext_wall: T
    basem_wall: T
    floor: T
    window: T
    roof_window: T
    door: T

class OtherMeasuresBase(BaseModel, Generic[T]):
    h_peri: T  # heating periphery (e.g. changing decentral to central heating system)
    hydr: T    # hydraulic balancing
    archi: T | None = None  # architect
    scaff: T | None = None  # scaffolding
    cons: T | None = None   # energy consulting

class RetrofitRawCostFunctionElements(EnvelopeBase[RetrofitCostFunctionFullType]):
    old: RetrofitCostFunctionFullType
    heating: RetrofitCostFunctionFullType
    fix: RetrofitCostFunctionFullType

# supply types for domestic hot water system
class SupplyType(BaseModel):
    with_c: float # with circulation
    wo_c: float # without circulation
    decentral: float # decentral distribution

class DistributionElements(BaseModel):
    D: float | Months | SupplyType # float: length between heat generator and vertical riser pipes in Meter (m)
    V: float | Months | SupplyType # float: length of (usually) vertical riser pipes in Meter (m)
    C: float | Months | SupplyType # float: length of connecting pipes in Meter (m)

class BuildingZones(BaseModel):
    heated: DistributionElements
    unheated: DistributionElements

class LengthFactorsDistribution(BaseModel): # factors for length estimation of distribution pipes
    c1: Optional[float] = None
    c2: Optional[float] = None
    c3: Optional[float] = None
    c4: Optional[float] = None
    c5: Optional[float] = None
    c6: Optional[float] = None
    c7: Optional[float] = None
    c8: Optional[float] = None
    c9: Optional[float] = None

class DomesticHotWaterSystem(BaseModel):
    U: DistributionElements # thermal transmittance of hot water pipes in Watt per Square Meter and Kelvin (W/(m^2*K))
    c: LengthFactorsDistribution # factors for length estimation of distribution pipes
    circulation: str | bool # circulation in hot water system: True | False | "decentral"
    generator_zone: str  # zone where generator is installed: "heated" | "unheated"
    net_type: int # network type of hot water system
    nu_s: float  # performance ratio for storage
    storage_age: int # age of hot water storage
    storage_zone: str # zone where storage is installed: "heated" | "unheated"
    Q_w_b_fixed: Optional[float] = None # fixed daily energy need for hot water in Kilowatt Hours per Day (kWh/d)

class DomesticHotWaterSystemWithNeed(DomesticHotWaterSystem):
    Q_w_b_day: float # daily energy need for hot water in Kilowatt Hours (kWh)

class DomesticHotWaterSystemWithDistribution(DomesticHotWaterSystemWithNeed):
    z: float # operation time of circulation pump in Hours (h)
    t_op_day: float # operation time of hot water distribution in Hours (h)
    temp_w_av: DistributionElements # average temperature of hot water in pipes in Celsius (°C)
    L: DistributionElements # length of distribution pipes in Meter (m)

class DomesticHotWaterSystemWithStorage(DomesticHotWaterSystemWithDistribution):
    f_N: float
    V_s: float

DomesticHotWaterSystemType = Union[DomesticHotWaterSystem, DomesticHotWaterSystemWithNeed,
                                    DomesticHotWaterSystemWithDistribution, DomesticHotWaterSystemWithStorage]

class HeatingSystem(BaseModel):
    U: DistributionElements # thermal transmittance of hot water pipes in Watt per Square Meter and Kelvin (W/(m^2*K))
    c: LengthFactorsDistribution # factors for length estimation of distribution pipes
    t_op_day: float # daily heating time in Hours (h)
    delta_temp_ce: float # temperature variation by heat transfer to room in Kelvin (K)
    net_type: int | str  # network type of heating system
    f_hydr: float # factor for hydraulic balancing
    temp_S: float # temperature for supply pipes in Celsius (°C)
    temp_R: float # temperature for return pipes in Celsius (°C)
    n: float # heating surface exponent
    storage_zone: Optional[str] = None  # zone where storage is installed: "heated" | "unheated"
    generator_zone: str  # zone where generator is installed: "heated" | "unheated"
    storage: bool  # heat storage used: True or False

class HeatingSystemWithHeatTime(HeatingSystem):
    beta_h_use: Months # utilization factor for heating
    t_h: Months # monthly heating times in Hours (h)
    t_h_op_day: Months #  daily operating time heating per month in Hours (h)
    d_h_op: Months  # monthly operating days heating in Days (d)
    t_h_op: Months  # monthly operating time heating in Hours (h)

class HeatingSystemWithDistribution(HeatingSystemWithHeatTime):
    temp_hc_av: Months # average temperature in heat circuit in Celsius (°C)
    L: DistributionElements # length of distribution pipes in Meter (m)
    beta_h_d: Months # average load level for a heating circuit

class HeatingSystemWithStorage(HeatingSystemWithDistribution):
    V_s: float # buffer storage volume in Litres (l)
    Q_P0_s_day: float # measured daily standby heat loss in Kilowatt Hours per Day (kWh/d)


HeatingSystemType = Union[HeatingSystem, HeatingSystemWithHeatTime, HeatingSystemWithDistribution,HeatingSystemWithStorage]

class InputHouseData(BaseModel):
    id: int
    name: Optional[str] = None
    envl: EnvelopeBase[EnvelopeElement | EnvelopeElementWithSolar]
    h: HeatingSystemType
    w: DomesticHotWaterSystemType
    iwu_size: str
    iwu_age: str
    A_living: Optional[float] = None # living area in Square Meter (m^2)
    delta_temp_EMS: float  # difference of temperature due to energy management system in Celsius (C°)
    f_adapt: float # adaptive factor for energy management system
    h_room: float  # floor-to-ceiling height in Meter (m)
    L_char: Optional[float] = None # characteristic length of building in Meter (m)
    n_f: int  # number of (heated) floors
    n_hu: int # number of housing units
    n_50: Optional[float] = None # air change rate at a pressure difference of 50 Pascal in per Hour (1/h)
    q_I: float  # internal energy sources in Watt Hours per Square Meter and Day (Wh/(m^2*d))
    q_el_b: float  # daily electricity demand for user applications, Wh/(m²·d), DIN-TS 18599-10 Tab. 5
    q_50: Optional[float] = None # area based air permeability at a pressure of 50 Pascal in Cubic Meter per Square Meter and Hour (m^3/(m^2*h))
    U_TB: float # thermal transmittance of thermal bridges in Watt per Square Meter and Kelvin (W/(m^2*K))
    V_e: float  # gross room volume in Cubic Meter (m^3)
    W_char: Optional[float] = None  # characteristic width of building in Meter (m)

class RetrofitHeatingSystemType(BaseModel):
    U: DistributionElements  # thermal transmittance of hot water pipes in Watt per Square Meter and Kelvin (W/(m^2*K))
    delta_temp_ce: float  # temperature variation by heat transfer to room in Kelvin (K)
    f_hydr: float  # factor for hydraulic balancing
    temp_S: float
    temp_R: float

class RetrofitDomesticHotWaterSystemType(BaseModel):
    U: DistributionElements  # thermal transmittance of hot water pipes in Watt per Square Meter and Kelvin (W/(m^2*K))

class RetrofitMeasureSelection(BaseModel):
    envl: EnvelopeBase[bool]
    other: OtherMeasuresBase[bool]

class RetrofitData(BaseModel):
    id: int
    name: Optional[str] = None
    envl: EnvelopeBase[RetrofitEnvelopeElement]
    U_TB: float  # thermal transmittance of thermal bridges in Watt per Square Meter and Kelvin (W/(m^2*K))
    n_50: Optional[float] = None  # air change rate at a pressure difference of 50 Pascal in per Hour (1/h)
    q_50: Optional[float] = None  # area based air permeability at a pressure of 50 Pascal in Cubic Meter per Square Meter and Hour (m^3/(m^2*h))
    h: RetrofitHeatingSystemType
    w: RetrofitDomesticHotWaterSystemType
    pre_applied: RetrofitMeasureSelection  # measures already completed before this scenario
    to_apply: RetrofitMeasureSelection     # measures to apply in this scenario

class RetrofitCostsUserParameters(BaseModel):
    i_con: float = 135.0
    i_loc: float = 1.026
    acc: float = 0.15
    price_heat: float = 0.1
    price_el: float = 0.30
    cop: float = 3.0

class RetrofitCostsParameters(BaseModel):
    name: Optional[str] = None
    i_con_2015: float # construction price index for reference year 2015
    i_con_2009_q1: float # construction price index for Q1 2009 (reference for heat pump costs)
    i_con: float # construction price index for current year
    i_loc: float  # local factor for current year
    acc: float # additional factor for ancillary construction costs
    price_heat: float # price per heat unit in Euro per Kilowatt Hour (€/kWh)
    price_el: float   # electricity price in Euro per Kilowatt Hour (€/kWh)
    cop: float        # COP of heat pump
    dh_install: RetrofitCostsParametersABType # district heating installation cost function
    dh_connect: RetrofitCostsParametersABType # district heating connection cost function (Hausanschluss)
    hp_install: RetrofitCostsParametersABType # heat pump installation cost function (area-based, A_living)
    hp_install_phi: RetrofitCostsParametersABType # heat pump installation cost function (load-based, Phi_h_max)
    envl: EnvelopeBase[RetrofitCostsParametersEnvelopeElement] # parameters for cost calculation for envelope elements
    other: OtherMeasuresBase[RetrofitCostsParametersABType | bool] # other costs for retrofit

class RetrofitMeasureCostData(BaseModel):
    id: int
    name: Optional[str] = None
    price_heat: float  # price per heat unit in Euro per Kilowatt Hour (€/kWh)
    dh_install: RetrofitCostsType | None = None  # district heating installation costs
    dh_connect: RetrofitCostsType | None = None  # district heating connection costs (Hausanschluss)
    hp_install: RetrofitCostsType | None = None  # heat pump installation costs
    envl: EnvelopeBase[RetrofitCostsType]  # cost data per envelope element
    other: OtherMeasuresBase[RetrofitCostsType]  # cost data for other measures

class RetrofitEffectiveCosts(BaseModel):
    id: int
    name: Optional[str] = None
    Q_el_b_year: float  # annual electricity demand for user applications in kWh
    Q_el_b_year_per_sqm: float  # annual electricity demand for user applications per sqm in kWh/m²
    price_heat: float  # price per heat unit in Euro per Kilowatt Hour (€/kWh)
    price_el: float   # electricity price in Euro per Kilowatt Hour (€/kWh)
    cop: float        # COP of heat pump
    dh_install: RetrofitCostsType | None = None  # district heating installation costs
    dh_connect: RetrofitCostsType | None = None  # district heating connection costs (Hausanschluss)
    hp_install: RetrofitCostsType | None = None  # heat pump installation costs
    old: RetrofitCostFunctionBaseType | RetrofitCostFunctionFullType
    new: RetrofitCostFunctionBaseType | RetrofitCostFunctionFullType
    fix: RetrofitCostFunctionBaseType | RetrofitCostFunctionFullType
    envl: EnvelopeBase[RetrofitCostFunctionBaseType]  # calculation results per envelope element
    other: OtherMeasuresBase[RetrofitCostFunctionBaseType]  # calculation results for other measures

class RetrofitRawCostFunction(BaseModel):
    id: int
    name: Optional[str] = None
    Q_el_b_year: float  # annual electricity demand for user applications in kWh
    Q_el_b_year_per_sqm: float  # annual electricity demand for user applications per sqm in kWh/m²
    dh_install: RetrofitCostsType | None = None  # district heating installation costs
    dh_connect: RetrofitCostsType | None = None  # district heating connection costs (Hausanschluss)
    hp_install: RetrofitCostsType | None = None  # heat pump installation costs
    raw: RetrofitRawCostFunctionElements # costs and savings for original building and each retrofit measure
    new: RetrofitCostFunctionFullType # costs and savings after full retrofit

###### Helper subclasses #########

class HouseDataWithRefVal(InputHouseData):
    A_use: float  # used floor area in Square Meter (m^2)
    A_NFA: float  # net floor area in Square Meter (m^2)
    A_NFA_hu_av: float # average area of housing unit in Square Meter (m^2)
    V: float  # net room volume in Cubic Meter (m^3)

class HouseDataWithElNeed(HouseDataWithRefVal):
    Q_el_b: Months  # monthly electricity demand for user applications in kWh
    Q_el_b_year: float  # annual electricity demand for user applications in kWh
    Q_el_b_year_per_sqm: float  # annual electricity demand for user applications per sqm in kWh/m²

class HouseDataWithTransmission(HouseDataWithElNeed):
    H_T: float # heat transfer coefficient for transmission in Watt per Kelvin (W/K)
    H_T_TB: float  # heat transfer coefficient for thermal bridges in Watt per Kelvin (W/K)
    H_T_FX: float # heat transfer coefficient for transmission including temperature correction factor in Watt per Kelvin (W/K)
    H_T_FXtime: float  # heat transfer coefficient for transmission including temperature correction factor for time constant in Watt per Kelvin (W/K)

class HouseDataWithVentilation(HouseDataWithTransmission):
    n_inf: float # air change rate for infiltration in per Hours (1/h)
    H_Vinf:float # heat transfer coefficient by infiltration in Watt per Kelvin (W/K)
    n_win: float # constant air change rate for window airing in per Hours (1/h)
    n_winmth: Months # monthly air change rate for window airing in per Hours (1/h)
    H_Vwin_con: float # constant heat transfer coefficient by window airing in Watt per Kelvin (W/K)
    H_Vwin: Months # monthly heat transfer coefficient by window airing in Watt per Kelvin (W/K)
    H_V: Months # monthly heat transfer coefficient by ventilation in Watt per Kelvin (W/K)

class HouseDataWithTemp(HouseDataWithVentilation):
    C_eff: float # effective heat capacity in Watt Hours per Kilogram and Kelvin (Wh/(kg*K))
    tau: float # thermal time constant in Hours (h)
    Phi_h_max: float # energy flow rate in Watt (W)
    f_ph: float # correction factor for partially heating
    f_RH: float # correction factor for reduced heating
    a_ph: float  # fraction of partially heating
    temp_ih: Months # reference temperature in Celsius (°C)
    temp_iRH: Months # reference temperature considering reduced heating in Celsius (°C)

class HouseDataWithSolar(HouseDataWithTemp):
    Q_S_tr: Months # solar heat gains from transparent surfaces in Kilowatt Hours (kWh)
    Q_S_opak_sink: Months # solar heat losses from opaque surfaces in Kilowatt Hours (kWh)
    Q_S_opak_source: Months # solar heat gains from opaque surfaces in Kilowatt Hours (kWh)

class HouseDataWithHNeed(HouseDataWithSolar):
    Q_T_sink: Months # heat sinks from transmission in Kilowatt Hours (kWh)
    Q_V_sink: Months # heat sinks from ventilation in Kilowatt Hours (kWh)
    Q_sink: Months # total heat sinks in Kilowatt Hours (kWh)
    Q_I_source_RB: Months # internal heat sources (residential buildings, persons/appliances/lighting) in Kilowatt Hours (kWh)
    Q_I_source_h: Months # internal heat sources from heating in Kilowatt Hours (kWh)
    Q_source0: Months # total heat sources before iteration in Kilowatt Hours (kWh)
    Q_h_b0: Months # balanced energy need for heating before iteration in Kilowatt Hours (kWh)
    eta0: Months # utilization factor before iteration
    Q_source: Months # total heat sources in Kilowatt Hours (kWh)
    Q_h_b: Months # balanced energy need for heating in Kilowatt Hours (kWh)
    eta: Months # utilization factor

class HouseDataWithDHWNeed(HouseDataWithHNeed):
    Q_w_b: Months # monthly energy need for hot water in Kilowatt Hours (kWh)
    Q_w_ce: Months  # monthly heat losses by heat transfer from tap in Kilowatt Hours (kWh) (assumed 0)

class HouseDataWithDHWDistribution(HouseDataWithDHWNeed):
    Q_w_d: BuildingZones # monthly energy losses by domestic hot water distribution in heated/unheated zones and distribution elements in Kilowatt Hours (kWh)
    Q_w_d_tot: Months # monthly energy losses by domestic hot water distribution in Kilowatt Hours (kWh)
    Q_I_w_d: Months # internal thermal heat gains from domestic hot water distribution in Kilowatt Hours (kWh)

class HouseDataWithDHWStorage(HouseDataWithDHWDistribution):
    Q_w_s: Months # monthly energy losses for domestic hot water storage in Kilowatt Hours (kWh)
    Q_I_w_s: Months # # monthly internal thermal heat gains from DHW storage in Kilowatt Hours (kWh)

class HouseDataWithDHWGains(HouseDataWithDHWStorage):
    Q_I_w: Months # monthly internal thermal heat gains from DHW in Kilowatt Hours (kWh)
    Q_I_w_gen: Months # monthly internal thermal heat gains from DHW generation in Kilowatt Hours (kWh) (assumed 0)

class HouseDataWithHTransfer(HouseDataWithDHWGains):
    Q_h_ce: Months # monthly heat losses by heat transfer from radiator in Kilowatt Hours (kWh)

class HouseDataWithHDistribution(HouseDataWithHTransfer):
    Q_h_d: BuildingZones # monthly energy losses by heat distribution in heated/unheated zones and distribution elements in Kilowatt Hours (kWh)
    Q_h_d_tot: Months # monthly energy losses by heat distribution in Kilowatt Hours (kWh)
    Q_I_h_d: Months # internal thermal heat gains from heat distribution in Kilowatt Hours (kWh)

class HouseDataWithHStorage(HouseDataWithHDistribution):
    Q_h_s: Months # monthly energy losses by heat storage in Kilowatt Hours (kWh)
    Q_I_h_s: Months # internal thermal heat gains from heat storage in Kilowatt Hours (kWh)

class HouseDataWithHGains(HouseDataWithHStorage):
    Q_I_h: Months # monthly internal thermal heat gains from heating in Kilowatt Hours (kWh)
    Q_I_h_gen: Months # monthly internal thermal heat gains from heat generation in Kilowatt Hours (kWh) (assumed 0)

class HouseDataWithHNeedIter(HouseDataWithHGains):
    i: Optional[int] = None # number of iterations
    e: Optional[float] = None # error after iterations
    Q_h_b_year: float # balanced energy need for heating after iteration per year in Kilowatt Hours (kWh)
    Q_h_b_year_per_sqm: float # balanced energy need for heating after iteration per year and square meter in Kilowatt Hours (kWh)

class HouseDataWithOutG(HouseDataWithHNeedIter):
    Q_h_outg: Months # generator output for heating in Kilowatt Hours (kWh)
    Q_h_outg_year: float # total generator output (energy needed for heating) per year in Kilowatt Hours (kWh)
    Q_h_outg_year_per_sqm: float  # total generator output (energy needed for heating) per year and square meter in Kilowatt Hours (kWh/m^2)
    Q_w_outg: Months # generator output for domestic hot water in Kilowatt Hours (kWh)
    Q_w_outg_year: float # total generator output (energy needed for hot water) per year in Kilowatt Hours (kWh)
    Q_w_outg_year_per_sqm: float  # total generator output (energy needed for hot water) per year and square meter in Kilowatt Hours (kWh/m^2)
    Q_outg: Months # total generator output (energy needed for heating and hot water) per month in Kilowatt Hours (kWh)
    Q_outg_year: float  # total generator output (energy needed for heating and hot water) per year in Kilowatt Hours (kWh)
    Q_outg_year_per_sqm: float  # total generator output (energy needed for heating and hot water) per year and square meter in Kilowatt Hours (kWh/m^2)
