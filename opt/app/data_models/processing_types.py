from typing import TypedDict, Optional
from pydantic import BaseModel
from app.data_models.back_end_model_data import CleanBuildingData, NodeId_int, EdgeId_int
from app.data_models.retrofit_model import InputHouseData, RetrofitData



class ConnectionInfo(TypedDict):
    edges: set[EdgeId_int]
    parallel_elec: int


MultiReachabilityMap = dict[NodeId_int, dict[NodeId_int, ConnectionInfo]]


class ConsumerConnectionInfo(TypedDict):
    edges: set[EdgeId_int]


ConsumerReachabilityMap = dict[NodeId_int, dict[NodeId_int, ConsumerConnectionInfo]]


class ClusterEntry(TypedDict):
    provider_id: NodeId_int  # grid node id of the supplying LV transformer/provider
    consumers: dict[NodeId_int, set[EdgeId_int]]
    edge_usage: dict[EdgeId_int, int]
    plot_ids: set[int]  # plot indices (positions in plots list) belonging to this cluster


ClusterType = dict[int, ClusterEntry]  # key: actual cluster vertex id
ClusterByProviderType = dict[NodeId_int, ClusterEntry]  # intermediate clustering result, keyed by provider id


class MeritOrderStep(TypedDict):
    building_id: int
    measure_key: str                      # envelope element key, e.g. 'roof', 'window', 'ext_wall'
    eff_savings_per_euro: float   # effectiveness of measure: saved energy per Euro (kWh/€)
    costs_total: float                    # variable measure cost (€)
    savings_energy_year: float            # heat consumption savings (kWh/a)
    savings_Phi_h_max: float              # peak load savings (W)
    savings_hp_install_phi_costs: float   # load-based HP installation cost savings (€)
    savings_dh_install_phi_costs: float  # load-based DH installation cost savings (€)


class ClusterRetrofitCostFunctionEntry(TypedDict):
    raw_conspt: tuple[list[float], list[float]]              # (x, y): cost (M€) vs. heat consumption (GWh/a)
    raw_load: tuple[list[float], list[float]]                # (x, y): cost (M€) vs. peak heating load (MW)
    linear_conspt: tuple[float,float]                        # (m, a): GWh/a = m*x + a
    linear_load: tuple[float,float]                          # (m, a): MW = m*x + a
    quadratic_conspt: tuple[float,float,float]               # (a2, a1, a0): GWh/a = a2*x^2 + a1*x + a0
    exponential_conspt: tuple[float,float]                   # (a, b): GWh/a = a*exp(-b*x)
    piecewise_linear_conspt: tuple[float,float,float,float]  # (x_break, m1, b, m2): GWh/a
    piecewise_linear_load: tuple[float,float,float,float]    # (x_break, m1, b, m2): MW
    fix_cost_total: float                                    # sum of all building fixed costs in cluster (M€)
    hp_fix_cost_total: float                                 # load-based HP cost at zero retrofit for cluster (M€)
    raw_hp_cost: tuple[list[float], list[float]]             # (x, y): cost (M€) vs. load-based HP installation cost (M€)
    linear_hp_cost: tuple[float,float]                       # (m, a): HP cost [M€] = m*x + a
    piecewise_linear_hp_cost: tuple[float,float,float,float] # (x_break, m1, b, m2): HP cost [M€]
    dh_fix_cost_total: float                                 # load-based DH cost at zero retrofit for cluster (M€)
    raw_dh_cost: tuple[list[float], list[float]]             # (x, y): cost (M€) vs. load-based DH installation cost (M€)
    linear_dh_cost: tuple[float,float]                       # (m, a): DH cost [M€] = m*x + a
    n_buildings: int                                         # number of merged buildings in cluster
    merit_order_steps: list[MeritOrderStep]                  # global merit order for this cluster, sorted by eff descending

ClusterRetrofitCostFunctionMap = dict[NodeId_int, ClusterRetrofitCostFunctionEntry]


class ClusterDemandValues(TypedDict):
    energy_consumption_pa: float
    energy_load: float
    electricity_consumption_pa: float
    electricity_load: float
    heat_consumption_pa: float
    heat_load: float
    house_num: int

class ClusterEdgeProperties(TypedDict):
    length: float
    resistance: float
    electrical_current: float

class NetworkConstants(TypedDict): # TODO: move to network constants
    default_height_above_sea_level: float
    # power-grid constants
    kwtogw: float # changing order of magnitude: Kilowatt to Gigawatt
    full_load_hour_yearly: float
    # heating constants
    district_heating_diameter: float
    district_heating_max_velocity: float
    district_heating_roughness: float
    district_heating_loss_coefficient: float
    district_heating_thermal_transmittance: float
    # parameters for source nodes
    slength: float
    smaxika: float  # also used for max ampacity if zero edge
    sres: float #default resistance


class BuildingAgeType(BaseModel):
    A: InputHouseData | RetrofitData | None  = None
    B: InputHouseData | RetrofitData
    C: InputHouseData | RetrofitData | None  = None
    D: InputHouseData | RetrofitData | None  = None
    E: InputHouseData | RetrofitData | None  = None
    F: InputHouseData | RetrofitData | None  = None
    G: InputHouseData | RetrofitData | None  = None
    H: InputHouseData | RetrofitData | None  = None
    I: InputHouseData | RetrofitData | None  = None
    J: InputHouseData | RetrofitData | None  = None
    K: InputHouseData | RetrofitData | None  = None
    L: InputHouseData | RetrofitData | None  = None

class BuildingSizeType(BaseModel):
    SFH: BuildingAgeType
    TH: BuildingAgeType
    MFH: BuildingAgeType
    AB: BuildingAgeType

class TabulaHouses(BaseModel):
    id: int
    name: Optional[str] = None
    building_size: BuildingSizeType

class MergedBuildingData(CleanBuildingData):
    ids_merged: list[int]
    id_plot: int

