from pydantic import BaseModel
from typing import List, Optional
from app.data_models.retrofit_model import EnvelopeBase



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
    h_supply: float | FlowDirectionType
    h_return: float | FlowDirectionType

# Classes for network

class OutputNetworkVertex(BaseModel):
    id: int
    name: Optional[str] = None
    U: Optional[float] # voltage in Volt (V)
    p: Optional[DirectionDHType] # pressure in district heating pipe in Bar (bar)
    t: Optional[HeatTechnologyType] = None # heat technology installed at node
    rload: Optional[EnergyType] = None  # power demand by energy type after renovation in Megawatt (MW)
    cload: Optional[EnergyCarrierType] = None # power demand by energy carrier in Megawatt (MW)
    injload: Optional[EnergyCarrierType] = None # injection capacity at source node in Megawatt (MW)
    rconspt: Optional[EnergyType] = None # energy demand by energy type after renovation in Gigawatt-hour per year (GWh/a)
    cconspt: Optional[EnergyCarrierType] = None # energy demand by energy carrier in Gigawatt-hour per year (GWh/a)
    injconspt: Optional[EnergyCarrierType] = None # injected energy at source node in Gigawatt-hour per year (GWh/a)
    injload_p: float = 0.0 # power for pump (district heating) at source node in Megawatt (MW)
    injload_T: float = 0.0 # power for water heating (district heating) at source node in Megawatt (MW)
    x_retro: Optional[float] = None # normalized renovation investment at cluster node in [0, 1] (0 = none, 1 = fully renovated), linear model
    x_retro1: Optional[float] = None # normalized renovation investment segment 1 in [0, xbreak_norm], piecewise model
    x_retro2: Optional[float] = None # normalized renovation investment segment 2 in [0, 1 - xbreak_norm], piecewise model

class OutputNetworkEdge(BaseModel):
    id: int
    name: Optional[str] = None
    epar: EnergyCarrierType # number of parallel cables/pipes
    P_e: FlowDirectionType # electric power in Megawatt (MW)
    P_dh: DirectionDHType # thermal power in Megawatt (MW)
    pbar: DirectionDHType # pressure difference in Bar (bar)
    T: DirectionDHType # temperature in district heating pipe in Degree Celsius (°C)
    v: DirectionDHType # flow velocity in district heating pipes in Meter per Second (m/s)

class OutputCosts(BaseModel):
    elec: float # annual costs for electricity in a Million Euro per year (Mio €/a)
    heat: float # annual costs for heat in a Million Euro per year (Mio €/a)
    trafo: float # total investment costs for transformer upgrades in a Million Euro (Mio €)
    pump: float # total investment costs for district heating pumps in a Million Euro (Mio €)
    cable: float # total investment costs for new electric cables in a Million Euro (Mio €)
    hp: float # total investment costs for heat pump installation in a Million Euro (Mio €)
    dh: float # total investment costs for district heating connections in a Million Euro (Mio €)
    pipe: float # total investment costs for new district heating pipes in a Million Euro (Mio €)
    retrofit: float # total annualized renovation investment costs in a Million Euro (Mio €)
    retrofit_fix: float # total annualized fixed renovation costs in a Million Euro (Mio €)
    total: float # annual total costs in a Million Euro per year (Mio €/a)

class OutputNetwork(BaseModel):
    id: int
    name: Optional[str] = None
    costs: OutputCosts
    vertices: List[OutputNetworkVertex]
    edges: List[OutputNetworkEdge]


class ClusterCosts(BaseModel):
    elec: float         # annual electricity costs (M€/a)
    heat: float         # annual district heating costs (M€/a)
    hp: float           # absolute HP installation investment (M€)
    dh: float           # absolute DH connection investment (M€)
    retrofit: float     # absolute variable renovation investment (M€)
    retrofit_fix: float # absolute fixed renovation costs (M€)
    total_opex: float   # total annual operating costs: elec + heat (M€/a)
    total_capex: float  # total capital investment: hp + dh + retrofit + retrofit_fix (M€)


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
    cost: float         # investment attributed to this measure (M€)
    savings_gwh_pa: float  # heat consumption savings (GWh/a)


class CleanBuildingOutput(BaseModel):
    id: int                      # MergedBuildingData.id
    cluster_id: int              # cluster vertex ID (matches CleanClusterOutput.id)
    x_retro_b: float             # per-building renovation progress in [0, 1]: applied_cost / total_variable_cost
    conspt_h_gwh_pa: float       # remaining heat consumption after applied measures (GWh/a)
    conspt_e_gwh_pa: float       # electricity consumption (GWh/a) — constant, not affected by retrofit
    retrofit_cost: float         # sum of applied measure costs (M€)
    retrofit_fix_cost: float     # fixed renovation costs if any measure applied, else 0.0 (M€)
    hp_cost: float               # HP installation cost attributed to this building (M€)
    dh_cost: float               # DH connection cost for this building (M€)
    measures: List[BuildingMeasure]  # applied renovation measures, sorted by merit-order efficiency


class ProviderCosts(BaseModel):
    trafo: float   # absolute transformer upgrade investment (M€)
    pump: float    # absolute DH pump installation investment (M€)


class CleanProviderOutput(BaseModel):
    id: int                        # provider/transformer node ID (not the synthetic source ID)
    name: Optional[str] = None
    injection_elec: bool
    injection_dh: bool
    injload: EnergyCarrierType     # injection peak capacity (MW)
    injconspt: EnergyCarrierType   # injected annual energy (GWh/a)
    costs: ProviderCosts


class EdgeCosts(BaseModel):
    cable: float   # absolute electric cable investment (M€)
    pipe: float    # absolute DH pipe investment (M€)


class CleanEdgeOutput(BaseModel):
    id: int
    name: Optional[str] = None
    epar: EnergyCarrierType        # parallel cables (elec) / pipes (dh)
    costs: EdgeCosts


class CleanNetworkOutput(BaseModel):
    id: int
    name: Optional[str] = None
    costs: OutputCosts             # total network costs from optimizer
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
    costs_total: float                   # total costs for measure in Euro (€)
    costs_total_cumulative_no_fix: float # cumulative costs of measures without fix costs ordered by effectiveness in Euro (€)
    savings_energy_year: float           # saved energy needed for heating and hot water per year in Kilowatt Hours (kWh)
    savings_energy_year_per_sqm: float   # saved energy needed for heating and hot water per year and Square Meter in Kilowatt Hours (kWh/m^2)
    savings_total_energy_per_cent: float # proportion of the saved energy compared to total energy of old state in Per Cent (%)
    eff_savings_per_euro: float          # effectiveness of measure: saved energy per Euro (kWh/€)
    savings_energy_costs_year_dh: float  # saved money per year with district heating (€/a)
    savings_energy_costs_year_hp: float  # saved money per year with heat pump (€/a)
    amortization_dh: float               # time for measure to be amortized with district heating (a)
    amortization_hp: float               # time for measure to be amortized with heat pump (a)
    amortization_cumulative_no_fix_dh: Optional[float] = None  # cumulative amortization without fix costs, district heating (a)
    amortization_cumulative_no_fix_hp: Optional[float] = None  # cumulative amortization without fix costs, heat pump (a)
    energy_costs_year_dh: float          # absolute energy costs per year with district heating (€/a)
    energy_costs_year_hp: float          # absolute energy costs per year with heat pump (€/a)

class RetrofitInstallCosts(BaseModel):
    dh_install: Optional[float] = None  # district heating installation costs in Euro (€)
    dh_connect: Optional[float] = None  # district heating connection costs (Hausanschluss) in Euro (€)
    hp_install: Optional[float] = None  # heat pump installation costs in Euro (€)

class CleanRetrofitCostType(BaseModel):
    id: int
    name: Optional[str] = None
    old: RetrofitStateSummary                  # baseline state incl. electricity demand (no costs or savings)
    new: RetrofitMeasureSummary                # state after full retrofit (costs + energy demand + savings)
    envl: EnvelopeBase[RetrofitMeasureSummary] # envelope measures — access via .roof, .window, ...
    heating: RetrofitMeasureSummary            # heating system measure
    fix: RetrofitMeasureSummary                # fixed costs (archi + scaff + cons)
    install_costs: RetrofitInstallCosts        # installation costs breakdown