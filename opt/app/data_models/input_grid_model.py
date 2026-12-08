from pydantic import BaseModel
from typing import List, Optional, Literal

from app.data_models.back_end_model_data import Coord2D
from app.data_models.output_models import EnergyCarrierType, HeatTechnologyType


class NetworkCosts(BaseModel):
    cable: float        # new backbone cable cost (M€/(km·parallel))
    cable_hc: float     # new house connection cable cost (M€/(km·parallel))
    elec: float         # electricity price (M€/GWh)
    heat: float         # district heating price (M€/GWh)
    trafo: float        # transformer upgrade cost (M€/MW)
    lshp: float         # large-scale heat pump installation cost (M€/MW_th)
    lshp_fix: float     # large-scale heat pump fixed cost (M€, once if any expansion)
    hp: float           # heat pump installation cost (M€/MW)
    dh: float           # DH connection cost (M€/MW)


class DNReference(BaseModel):
    reference: str      # DN class supplying the pipe data until the flow is known
    reference_flow: str # DN class sizing the q bound; permissive so it cannot shape the topology


class NetworkBeta(BaseModel):
    cable: int          # economic lifetime of cables (a)
    pipe: int           # economic lifetime of DH pipes (a)
    trafo: int          # economic lifetime of transformers (a)
    lshp: int           # economic lifetime of large-scale heat pump (a)
    hp: int             # economic lifetime of heat pumps (a)
    dh_install: int     # economic lifetime of DH building-side installation (a)
    retrofit: int       # economic lifetime of retrofit measures (a)


class NetworkOM(BaseModel):
    cable: float        # O&M rate for cables (fraction of CAPEX per year)
    pipe: float         # O&M rate for DH pipes
    trafo: float        # O&M rate for transformers
    lshp: float         # O&M rate for large-scale heat pump
    hp: float           # O&M rate for heat pumps
    dh_install: float   # O&M rate for DH building-side installation
    retrofit: float     # O&M rate for retrofit measures


class NetworkParams(BaseModel):
    par_max_e: int              # max additional parallel electric cables per edge
    u_max: float                # max voltage at injection nodes (V)
    u_min_inj: float            # min voltage at injection nodes — transformer tap regulation band (V)
    u_min: float                # min voltage at demand/interior nodes (V)
    u_mean: float               # nominal voltage (V)
    elec_coef: float            # √3 for three-phase power
    WtoMW: float                # unit conversion W → MW
    pow_fac_e: float            # electric power factor
    mu_e: float                 # electric simultaneity factor
    cop: float                  # coefficient of performance (building heat pump)
    cop_dh: float               # coefficient of performance (central DH heat source)
    load_max_trafo: float       # max transformer load ratio
    par_max_dh: int             # max additional parallel DH pipes per edge
    p_max: float                # max DH supply pressure (bar)
    p_min: float                # min DH supply pressure (bar)
    p_inj: float                # DH injection pressure (bar)
    p_ret: float                # DH return pressure (bar)
    bar_to_Pa: float            # unit conversion bar → Pa
    T_max: float                # max DH supply temperature (°C)
    T_ret: float                # DH return temperature (°C)
    T_ext: float                # external reference temperature (°C)
    pow_fac_dh: float           # DH power factor
    T_mean_s: Optional[float] = None  # design supply spread override; None derives it from pow_fac_dh
    T_mean_r: Optional[float] = None  # design return spread override; None derives it from pow_fac_dh
    mu_dh: float                # DH simultaneity factor
    rho: float                  # DH fluid density (kg/m³)
    c_p: float                  # DH fluid specific heat capacity (J/(kg·K))
    zeta: float                 # DH pipe local loss coefficient
    nu_dh: float                # DH fluid kinematic viscosity (m²/s)
    eta_pump: float             # DH circulation pump efficiency (hydraulic/electric)
    delta_p_min: float          # min differential pressure at DH demand nodes (bar)
    g: float                    # gravitational acceleration (m/s²)
    costs: NetworkCosts
    beta: NetworkBeta
    f_OM: NetworkOM
    delta: float                # discount rate for annuity calculation
    dn_reference: dict[str, DNReference]  # DN references per edge role: backbone, cluster, source
    hc_cost_by_length: bool = False  # house connections priced per metre instead of per building


# also add type dictionary mapping to SE units

class InputNetworkVertex(BaseModel):
    id: int
    name: Optional[str]
    load_h_mw: float # thermal (heat) power demand in Megawatt (MW)
    load_e_mw: float # electric power demand in Megawatt (MW)
    conspt_h_gwh_pa: float # thermal (heat) energy demand in Gigawatt-hour per year (GWh/a)
    conspt_e_gwh_pa: float # electric energy demand in Gigawatt-hour per year (GWh/a)
    injection_elec: bool # injection node for electricity: yes|no
    injection_dh: bool # injection node for district heating: yes|no
    demand_node: bool # consumption node: yes|no
    height_m_MSL: float # height above sea level in Meter (m)
    consumers_per_cluster: int # consumer nodes per cluster
    # retrofit cost function coefficients (None for non-demand nodes)
    # x = renovation investment in M€, y = remaining heat demand in GWh/a
    retrofit_x_max: Optional[float] = None # maximum renovation investment (M€) — upper bound for x_retro
    retrofit_fix_cost_total: Optional[float] = None  # sum of all building fixed costs in cluster (M€)
    retrofit_cost_fn_linear: Optional[tuple[float, float]] = None # (m, a): heat conspt [GWh/a] = m*x + a
    retrofit_cost_fn_linear_load: Optional[tuple[float, float]] = None # (m, a): heat load [MW] = m*x + a
    retrofit_cost_fn_piecewise: Optional[tuple[float, float, float, float]] = None # (x_break, m1, b, m2): heat conspt [GWh/a]
    retrofit_cost_fn_piecewise_load: Optional[tuple[float, float, float, float]] = None # (x_break, m1, b, m2): heat load [MW]
    # DH and HP cost functions (None for non-demand nodes)
    hp_fix_cost_total: Optional[float] = None # load-based HP installation cost at zero retrofit for cluster (M€)
    hp_cost_fn_linear: Optional[tuple[float, float]] = None # (m, a): load-based HP cost [M€] = m*x + a
    hp_cost_fn_piecewise: Optional[tuple[float, float, float, float]] = None # (x_break, m1, b, m2): load-based HP cost [M€]
    dh_fix_cost_total: Optional[float] = None # load-based DH installation cost at zero retrofit for cluster (M€)
    dh_cost_fn_linear: Optional[tuple[float, float]] = None # (m, a): load-based DH cost [M€] = m*x + a
    buildings_per_cluster: Optional[int] = None # merged buildings in cluster (drives parallel_dh and dh_connect costs)
    trafo_mw_0: Optional[float] = None  # existing transformer capacity at injection node (MW)
    lshp_mw_0: Optional[float] = None   # existing large-scale heat pump capacity at injection node (MW_th)


class InputNetworkEdge(BaseModel):
    id: int
    name: Optional[str]
    from_vertex_id: int
    to_vertex_id: int
    length_km: float # length of edge in Kilometer (km)
    ohm_per_km: float # electric resistance in Ohm per Kilometer (Ohm/km)
    max_i_ka: float # maximal electric current in Kiloampere (kA)
    parallel_elec: int # number of existing electric cables
    no_elec: bool # true, if no electric cables are allowed
    parallel_dh: int # number of existing district heating pipes; pipe data comes from the DN catalog
    no_dh: bool # true, if no district heating pipes are allowed


class InputGridNetwork(BaseModel):
    id: int
    name: Optional[str]
    vertices: List[InputNetworkVertex]
    edges: List[InputNetworkEdge]


#################################################################

# Clean input types: frontend-friendly baseline state (pre-optimization), analog to
# CleanNetworkOutput in output_models.py

class CleanClusterInput(BaseModel):
    id: int                        # cluster vertex id (matches InputNetworkVertex.id)
    name: Optional[str] = None     # cluster name, e.g. "<provider_name>_cluster"
    conspt_h_gwh_pa: float          # baseline heat energy demand in Gigawatt-hour per year (GWh/a)
    conspt_e_gwh_pa: float          # baseline electricity energy demand in Gigawatt-hour per year (GWh/a)
    load_h_mw: float                # baseline heat power demand (peak load) in Megawatt (MW)
    load_e_mw: float                # baseline electric power demand (peak load) in Megawatt (MW)
    consumers_per_cluster: int      # number of consumer nodes in this cluster
    retrofit_x_max: float           # maximum renovation investment for the cluster (M€) — upper
                                     # bound for x_retro
    retrofit_fix_cost_total: float  # sum of all building fixed retrofit costs in cluster (M€)
    hp_cost_baseline: float        # HP install cost at x_retro=0 (baseline), M€ — equals hp_cost_fn_linear[1]
    dh_cost_baseline: float        # DH install cost at x_retro=0 (baseline), M€ — equals dh_cost_fn_linear[1]
    dh_connect_total: float        # n_consumers * C^{DH,install} global param (M€) — house connection costs


class CleanBuildingInput(BaseModel):
    id: int                        # RetrofitRawCostFunction.id / MergedBuildingData.id
    name: Optional[str] = None     # building name
    cluster_id: int                # link to CleanClusterInput.id
    A_NFA: float                      # net floor area (DIN V 18599 reference area) in m²
    conspt_h_kwh_pa: float          # raw.old.Q_outg_year, kWh/a (native unit, no GWh conversion) —
                                     # baseline heat consumption (total generator output for
                                     # heating and hot water), before renovation
    conspt_h_kwh_per_sqm: float     # raw.old.Q_outg_year_per_sqm, kWh/m²/a — baseline heat
                                     # consumption per m² A_NFA, before renovation
    conspt_e0_kwh_pa: float         # Q_el_b_year, kWh/a (native unit, no GWh conversion) —
                                     # baseline electricity demand for user applications only (no HP)
    Phi_h_max: float                # raw.old.Phi_h_max (W) — maximal heating load
                                     # (DIN/TS 18599-2 Annex B), baseline before renovation
    retrofit_cost_total: float      # new.costs_total (excl. fix costs), €
    retrofit_fix_cost: float        # raw.fix.costs_total, €
    retrofit_savings_kwh_pa: float  # new.savings_energy_year, kWh/a (native unit, no GWh conversion)
    hp_install_cost: float          # raw.old.hp_install_phi_costs, €, load-based (Phi_h_max)
                                     # baseline before renovation — consistent with the cluster's
                                     # hp_cost_baseline
    dh_install_cost: Optional[float] = None  # raw.old.dh_install_phi_costs, €, load-based (Phi_h_max)
    dh_connect_cost: Optional[float] = None  # C^{DH,install} global param converted to €/house


class CleanProviderInput(BaseModel):
    id: int                        # provider/transformer node id (not synthetic source id)
    name: Optional[str] = None     # provider/transformer name
    source: bool                   # True if this provider has an injection source node
    injection_elec: bool           # injection node for electricity: yes|no (from source vertex)
    injection_dh: bool             # injection node for district heating: yes|no (from source vertex)


class CleanEdgeInput(BaseModel):
    id: int                        # edge id (matches InputNetworkEdge.id)
    name: Optional[str] = None     # edge name
    epar: EnergyCarrierType         # existing parallel cables (elec) / pipes (dh)
    length_km: float                # length of edge in Kilometer (km)
    cluster_id: Optional[int] = None  # set for cluster (house connection) edges, None for backbone


class CleanNetworkInputSummary(BaseModel):
    n_consumers: int               # total number of consumers across all clusters
    load: EnergyCarrierType        # total baseline peak load by carrier: elec (MW), dh = heat (MW)
    conspt: EnergyCarrierType      # total baseline annual consumption by carrier (GWh/a)
    retrofit_cost_total: float     # total variable renovation investment budget across all buildings (M€)
    retrofit_fix_cost_total: float # total fixed renovation costs across all buildings (M€)
    hp_cost_total: float           # total baseline HP installation cost across all buildings (M€)
    dh_cost_total: float           # total baseline DH installation cost across all buildings (M€)
    dh_connect_total: float        # total DH house connection costs across all clusters (M€)


class CleanNetworkInput(BaseModel):
    id: int                        # network id (matches InputGridNetwork.id)
    name: Optional[str] = None     # network name
    summary: CleanNetworkInputSummary         # aggregated baseline totals across the whole network
    clusters: List[CleanClusterInput]    # baseline demand and retrofit cost data per cluster
    buildings: List[CleanBuildingInput]  # baseline retrofit data per building
    providers: List[CleanProviderInput]  # provider/transformer nodes
    edges: List[CleanEdgeInput]          # existing grid edges (backbone + cluster house-connection edges, excl. source edges)


#################################################################

# User-specified scenario constraints passed to the optimizer

class ClusterUserInput(BaseModel):
    id: int                              # cluster vertex id (matches CleanClusterInput.id)
    t: Optional[HeatTechnologyType] = None       # fix heat technology mix (dh, hp in [0,1]); None = optimize
    x_retro_fix: Optional[float] = None  # fix retrofit progress to this exact value in [0, 1]; None = optimize
    x_retro_lb: Optional[float] = None   # lower bound on retrofit progress in [0, 1]; e.g. 0.2 = already 20% renovated
    x_retro_ub: Optional[float] = None   # upper bound on retrofit progress in [0, 1]; e.g. 0.8 = max 80% renovatable


class ProviderUserInput(BaseModel):
    id: int                      # transformer node ID (matches CleanProviderInput.id)
    injection_elec: bool = True  # False = disable electricity injection at this provider
    injection_dh: bool = True    # False = disable district heating injection at this provider


# TODO: this optional logic is not fault tolerant, force there to be global x_retro_... so there is always a fallback
#  and combine so if both bounds have the same value its the same as fix
#  The default should then just be the range, aka [0, 1], the rest is handled by whoever reads this
#  For the HeatTechnologyType this works better as there you don't give as range but only ever a fixed mix or nothing to denote "optimize"
class InputUserNetwork(BaseModel):
    # global constraints — fallback for all clusters without an explicit per-cluster spec
    t: Optional[HeatTechnologyType] = None       # fallback heat technology mix; used when cluster has no t set
    x_retro_fix: Optional[float] = None          # fallback retrofit fix in [0, 1]; used when cluster has no x_retro_fix set
    x_retro_lb: Optional[float] = None           # fallback lower bound on retrofit in [0, 1]; used when cluster has no x_retro_lb set
    x_retro_ub: Optional[float] = None           # fallback upper bound on retrofit in [0, 1]; used when cluster has no x_retro_ub set
    # per-cluster constraints — take priority over global specs
    cluster: List[ClusterUserInput] = []         # per-cluster user constraints (keyed by ClusterUserInput.id)
    # per-provider constraints
    provider: List[ProviderUserInput] = []       # per-provider injection enable/disable (keyed by transformer node ID)


#################################################################

# Simplified street network: energy-network connections (provider-provider and
# house-provider) matched onto the simplified street network, ready for the
# frontend to draw directly. See app/data_provider/processing/street_network.

class CleanStreetNode(BaseModel):
    node_id: int
    coord: Coord2D
    degree: int          # degree within this simplified network (not the raw street network)


class CleanStreetEdge(BaseModel):
    edge_id: int
    node_ids: tuple[int, int]
    kind: Literal["provider_provider", "house_provider"]


class CleanStreetNetwork(BaseModel):
    nodes: List[CleanStreetNode]              # only nodes touched by the edges below
    edges: List[CleanStreetEdge]              # only street edges actually used
    provider_to_street_node: dict[int, int]   # provider grid node id -> street node id
    building_to_street_node: dict[int, int]   # building id -> house street node id
    network_edge_segments: dict[int, list[int]]  # InputNetworkEdge.id -> [street_edge_id, ...]
    hc_segments: dict[int, dict[int, list[int]]]  # InputNetworkEdge.id (cluster edge) -> {building_id: [street_edge_id, ...]} ordered provider->house
