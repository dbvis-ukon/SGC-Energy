from pydantic import BaseModel
from typing import List, Optional
from app.data_models.retrofit_model import EnvelopeBase, RetrofitTransmission, RetrofitFixCosts



###############################################################################


class SolverInfeasibleError(Exception):
    """Raised when SCIP reports an infeasible or unbounded result."""
    def __init__(self, termination_condition, result=None):
        self.termination_condition = termination_condition
        self.result = result  # solver result of the failed solve, for logging
        super().__init__(f"Solver returned non-optimal status: {termination_condition}")


###############################################################################

# Helper classes for structure

# heat technology
class HeatTechnologyType(BaseModel):
    dh: float # district heating
    hp: float # heat pump

# energy types
class EnergyType(BaseModel):
    elec: float # electricity
    heat: float # heat

# energy carriers
class EnergyCarrierType(BaseModel):
    elec: float # electricity
    dh: float  # district heating

# flow directions on edge
class FlowDirectionType(BaseModel):
    f_in: float
    f_out: float

# direction in district heating network (two pipes per edge needed for supply and return)
class DirectionDHType(BaseModel):
    h_supply: float | FlowDirectionType | None = None
    h_return: float | FlowDirectionType | None = None

# Classes for network

class OutputNetworkVertex(BaseModel):
    id: int
    name: Optional[str] = None
    U: Optional[float] = None # voltage in Kilovolt (kV); nonlinear model only
    U_sq: Optional[float] = None # squared voltage in kV²; DC-linear model only (see U)
    p: Optional[DirectionDHType] # pressure in district heating pipe in Bar (bar)
    t: Optional[HeatTechnologyType] = None # heat technology installed at node
    rload: Optional[EnergyType] = None  # power demand by energy type after renovation in Megawatt (MW)
    cload: Optional[EnergyCarrierType] = None # power demand by energy carrier in Megawatt (MW)
    injload: Optional[EnergyCarrierType] = None # injection capacity at source node in Megawatt (MW)
    rconspt: Optional[EnergyType] = None # energy demand by energy type after renovation in Gigawatt-hour per year (GWh/a)
    cconspt: Optional[EnergyCarrierType] = None # energy demand by energy carrier in Gigawatt-hour per year (GWh/a)
    injload_p: float = 0.0 # power for pump (district heating) at source node in Megawatt (MW)
    injload_T: float = 0.0 # power for water heating (district heating) at source node in Megawatt (MW)
    T: Optional[DirectionDHType] = None # temperature at node in district heating network in Degree Celsius (°C)
    x_retro: Optional[float] = None # normalized renovation investment at cluster node in [0, 1] (0 = none, 1 = fully renovated), linear model
    x_retro1: Optional[float] = None # normalized renovation investment segment 1 in [0, xbreak_norm], piecewise model
    x_retro2: Optional[float] = None # normalized renovation investment segment 2 in [0, 1 - xbreak_norm], piecewise model

class OutputNetworkEdge(BaseModel):
    id: int
    name: Optional[str] = None
    epar: EnergyCarrierType # number of parallel cables/pipes
    P_e: FlowDirectionType # electric power in Megawatt (MW)
    P_dh: DirectionDHType # thermal power in Megawatt (MW)
    pbar: Optional[DirectionDHType] = None # pressure difference in Bar (bar)
    q: DirectionDHType # volumetric flow in district heating pipes in m³/s
    v: Optional[DirectionDHType] = None # flow velocity in m/s (only in pr_model_dh=True)
    T_e: DirectionDHType # temperature at the pipe ends in Degree Celsius (°C), f_in at from-node
    selected_dn_class: Optional[str] = None # DN class assigned to the pipe on this edge

class OutputCosts(BaseModel):
    elec: float        # annual costs for electricity (Mio €/a)
    heat: float        # annual costs for district heating energy (Mio €/a)
    trafo: float       # investment costs for transformer upgrades (Mio €)
    lshp: float        # investment costs for large-scale heat pump installation (Mio €)
    pump_op: float     # annual electricity costs of the DH circulation pump (Mio €/a)
    cable: float       # investment costs for new backbone electric cables (Mio €)
    cable_hc: float    # investment costs for electric house connections (Mio €)
    hp: float          # investment costs for heat pump installation (Mio €)
    dh_install: float  # investment costs for DH building-side installation (Mio €)
    dh_connect: float  # investment costs for DH street connections per cluster (Mio €)
    pipe: float        # investment costs for new backbone DH pipes (Mio €)
    retrofit: float    # annualized variable renovation investment (Mio €)
    retrofit_fix: float # annualized fixed renovation costs (Mio €)
    total: float       # total costs (Mio €/a)

class OutputNetwork(BaseModel):
    id: int
    name: Optional[str] = None
    costs: OutputCosts
    vertices: List[OutputNetworkVertex]
    edges: List[OutputNetworkEdge]
    injconspt: Optional[EnergyCarrierType] = None # total injected energy for the whole network in Gigawatt-hour per year (GWh/a)


class ClusterCosts(BaseModel):
    elec: float         # annual electricity costs (M€/a)
    heat: float         # annual district heating costs (M€/a)
    hp: float           # HP installation investment (M€)
    dh_install: float   # DH building-side installation investment (M€)
    dh_connect: float   # DH street connection investment (M€)
    cable_hc: float     # electric house connection investment (M€)
    retrofit: float     # variable renovation investment (M€)
    retrofit_fix: float # fixed renovation costs (M€)
    total_opex: float   # total annual operating costs: elec + heat (M€/a)
    total_capex: float  # total capital investment: hp + dh_install + dh_connect + cable_hc + retrofit + retrofit_fix (M€)


class CleanClusterOutput(BaseModel):
    id: int                      # cluster vertex ID (matches OutputNetworkVertex.id)
    name: Optional[str] = None
    t: HeatTechnologyType        # installed heat technology: t.dh, t.hp in [0, 1]
    cload: EnergyCarrierType     # peak load by carrier (MW)
    cconspt: EnergyCarrierType   # annual consumption by carrier (GWh/a)
    x_retro: float               # effective renovation progress in [0, 1]: x_retro or x_retro1 + x_retro2
    costs: ClusterCosts


class BuildingMeasure(BaseModel):
    key: str            # envelope element key: 'roof', 'window', 'ext_wall', 'floor', ...
    applied: float      # fraction applied in [0, 1]: 1.0 = fully applied, < 1 = partial at budget boundary
    cost: float         # investment attributed to this measure (€)
    savings_kwh_pa: float  # heat consumption savings (kWh/a)


class CleanBuildingOutput(BaseModel):
    id: int                      # MergedBuildingData.id
    cluster_id: int              # cluster vertex ID (matches CleanClusterOutput.id)
    x_retro_b: float             # per-building renovation progress in [0, 1]: applied_cost / total_variable_cost
    A_NFA: float                 # net floor area (DIN V 18599 reference area) in m²
    conspt_h_kwh_pa: float       # remaining heat consumption after applied measures (kWh/a)
    conspt_h_kwh_per_sqm: float  # remaining heat consumption per m² A_NFA after applied measures (kWh/m²/a)
    conspt_dh_kwh_pa: float      # district heating demand: t_dh * remaining heat consumption (kWh/a)
    conspt_e0_kwh_pa: float      # baseline electricity (kWh/a) — user applications only, not affected by retrofit
    conspt_e_kwh_pa: float       # total electricity (kWh/a) — user applications + HP share (remaining_q * t_hp / COP)
    el_cost: float               # annual electricity cost (€/a): conspt_e_kwh_pa * costs.elec [€/kWh]
    h_cost: float                # annual district heating cost (€/a): conspt_dh_kwh_pa * costs.heat [€/kWh]
    retrofit_cost: float         # sum of applied measure costs (€)
    retrofit_fix_cost: float     # fixed renovation costs if any measure applied, else 0.0 (€)
    hp_cost: float               # HP installation cost attributed to this building (€)
    dh_cost: float               # DH connection cost for this building (€)
    measures: List[BuildingMeasure]  # applied renovation measures, sorted by merit-order efficiency


class ProviderCosts(BaseModel):
    trafo: float   # absolute transformer upgrade investment (M€)
    lshp: float    # absolute large-scale heat pump investment (M€)
    pump_op: float # annual electricity costs of the DH circulation pump (M€/a)


class CleanProviderOutput(BaseModel):
    id: int                        # provider/transformer node ID (not the synthetic source ID)
    name: Optional[str] = None
    injection_elec: bool
    injection_dh: bool
    injload: EnergyCarrierType     # injection peak capacity (MW)
    costs: ProviderCosts
    U: Optional[float] = None              # voltage at provider node (kV)
    p: Optional[DirectionDHType] = None    # DH pressure at provider node (bar)
    T: Optional[DirectionDHType] = None    # DH temperature at provider node (°C)


class EdgeCosts(BaseModel):
    cable: float   # absolute electric cable investment (M€)
    pipe: float    # absolute DH pipe investment (M€)


class CleanEdgeOutput(BaseModel):
    id: int
    name: Optional[str] = None
    epar: EnergyCarrierType        # parallel cables (elec) / pipes (dh)
    costs: EdgeCosts
    q: DirectionDHType             # volumetric flow per single pipe (m³/s), signed by edge direction
    v: Optional[DirectionDHType] = None  # flow velocity (m/s), only from the MIQCP phase
    cluster_id: Optional[int] = None  # set for cluster (house connection) edges, None for backbone
    selected_dn_class: Optional[str] = None  # DN class assigned to the pipe on this edge


class CleanNetworkOutput(BaseModel):
    id: int
    name: Optional[str] = None
    costs: OutputCosts             # total network costs from optimizer
    injconspt: Optional[EnergyCarrierType] = None  # total injected energy for the whole network in Gigawatt-hour per year (GWh/a)
    t: HeatTechnologyType          # consumer-weighted heat technology share across all clusters
    x_retro: float                 # budget-weighted average retrofit progress across all clusters in [0, 1]
    clusters: List[CleanClusterOutput]
    buildings: List[CleanBuildingOutput]
    providers: List[CleanProviderOutput]
    edges: List[CleanEdgeOutput]

#################################################################

# Retrofit output types

class RetrofitStateSummary(BaseModel):
    Q_outg_year: float                   # total generator output (energy needed for heating and hot water) per year in Kilowatt Hours (kWh)
    Q_outg_year_per_sqm: float           # total generator output (energy needed for heating and hot water) per year and Square Meter in Kilowatt Hours (kWh/m^2)
    Phi_h_max: float                     # maximal heating load (DIN/TS 18599-2 Annex B) in Watt (W)
    Q_el_b_year: float                   # annual electricity demand for user applications in Kilowatt Hours (kWh)
    Q_el_b_year_per_sqm: float           # annual electricity demand for user applications per Square Meter (kWh/m^2)
    hp_install_phi_costs: float          # heat pump installation costs based on Phi_h_max at baseline state in Euro (€)
    hp_install_phi_costs_per_sqm: float  # heat pump installation costs based on Phi_h_max per Square Meter (€/m^2)
    dh_install_phi_costs: float          # DH installation costs based on Phi_h_max at baseline state in Euro (€)
    dh_install_phi_costs_per_sqm: float  # DH installation costs based on Phi_h_max per Square Meter (€/m^2)
    energy_costs_year_dh: float          # absolute energy costs per year with district heating (€/a) = Q_outg_year * price_heat
    energy_costs_year_hp: float          # absolute energy costs per year with heat pump (€/a) = Q_outg_year * (price_el / cop)

class RetrofitMeasureSummary(BaseModel):
    Q_outg_year: float                   # total generator output (energy needed for heating and hot water) per year in Kilowatt Hours (kWh)
    Q_outg_year_per_sqm: float           # total generator output (energy needed for heating and hot water) per year and Square Meter in Kilowatt Hours (kWh/m^2)
    Phi_h_max: float                     # maximal heating load (DIN/TS 18599-2 Annex B) in Watt (W)
    savings_Phi_h_max: float             # reduction in maximal heating load compared to previous merit-order step in Watt (W)
    hp_install_phi_costs: float          # heat pump installation costs based on Phi_h_max at this merit-order step in Euro (€)
    hp_install_phi_costs_per_sqm: float  # heat pump installation costs based on Phi_h_max per Square Meter (€/m^2)
    savings_hp_install_phi_costs: float  # reduction in load-based HP installation costs compared to previous merit-order step in Euro (€)
    dh_install_phi_costs: float          # DH installation costs based on Phi_h_max at this merit-order step in Euro (€)
    dh_install_phi_costs_per_sqm: float  # DH installation costs based on Phi_h_max per Square Meter (€/m^2)
    savings_dh_install_phi_costs: float  # reduction in load-based DH installation costs compared to previous merit-order step in Euro (€)
    costs_total: float                   # total costs for measure in Euro (€)
    costs_total_cumulative_no_fix: float # cumulative costs of measures without fix costs ordered by effectiveness in Euro (€)
    savings_energy_year: float           # saved energy needed for heating and hot water per year in Kilowatt Hours (kWh)
    savings_energy_year_per_sqm: float   # saved energy needed for heating and hot water per year and Square Meter in Kilowatt Hours (kWh/m^2)
    savings_total_energy_per_cent: float # proportion of the saved energy compared to total energy of old state in Per Cent (%)
    eff_savings_per_euro: float          # effectiveness of measure: saved energy per Euro (kWh/€)
    savings_energy_costs_year_dh: float  # saved money per year with district heating (€/a)
    savings_energy_costs_year_hp: float  # saved money per year with heat pump (€/a)
    amortization_dh: Optional[float] = None  # time for measure to be amortized with district heating (a)
    amortization_hp: Optional[float] = None  # time for measure to be amortized with heat pump (a)
    amortization_cumulative_no_fix_dh: Optional[float] = None  # cumulative amortization without fix costs, district heating (a)
    amortization_cumulative_no_fix_hp: Optional[float] = None  # cumulative amortization without fix costs, heat pump (a)
    energy_costs_year_dh: float          # absolute energy costs per year with district heating (€/a)
    energy_costs_year_hp: float          # absolute energy costs per year with heat pump (€/a)

class RetrofitInstallCosts(BaseModel):
    dh_install: Optional[float] = None  # district heating installation costs in Euro (€)
    dh_connect: Optional[float] = None  # district heating connection costs (Hausanschluss) in Euro (€)
    hp_install: Optional[float] = None  # heat pump installation costs in Euro (€)

class HeatSupplyAnnualCosts(BaseModel):
    capital: float  # annuity of installation investment, net (€/a)
    om: float       # operation and maintenance, net (€/a)
    energy: float   # energy costs, net (€/a)
    total: float    # capital + om + energy, net (€/a)

class RetrofitAnnualCosts(BaseModel):
    hp: HeatSupplyAnnualCosts  # heat pump supply
    dh: HeatSupplyAnnualCosts  # district heating supply incl. house connection

class CleanRetrofitOutput(BaseModel):
    id: int
    name: Optional[str] = None
    old: RetrofitStateSummary                  # baseline state incl. electricity demand (no costs or savings)
    new: RetrofitMeasureSummary                # state after full retrofit (costs + energy demand + savings)
    envl: EnvelopeBase[Optional[RetrofitMeasureSummary]]  # envelope measures, None without area
    heating: RetrofitMeasureSummary            # heating system measure
    fix: RetrofitFixCosts                      # fix costs per item, net
    costs_total_incl_fix: float                # new.costs_total + fix.total, net (€)
    install_costs: RetrofitInstallCosts        # installation costs breakdown
    annual_costs_old: RetrofitAnnualCosts      # annual heat supply costs before retrofit
    annual_costs_new: RetrofitAnnualCosts      # annual heat supply costs after full retrofit
    annual_costs_savings: RetrofitAnnualCosts  # annual_costs_old - annual_costs_new
    transmission: RetrofitTransmission         # transmission loss per element, old and new