from pydantic import BaseModel
from typing import List, Optional


class NetworkCosts(BaseModel):
    cable: float        # new backbone cable cost (M€/(km·parallel))
    cable_hc: float     # new house connection cable cost (M€/(km·parallel))
    pipe: float         # new backbone DH pipe cost (M€/(km·parallel))
    pipe_hc: float      # new house connection DH pipe cost (M€/(km·parallel))
    elec: float         # electricity price (M€/GWh)
    heat: float         # district heating price (M€/GWh)
    trafo: float        # transformer upgrade cost (M€/MW)
    pump: float         # DH pump installation cost (M€/MW)
    hp: float           # heat pump installation cost (M€/MW)
    dh: float           # DH connection cost (M€/MW)


class NetworkBeta(BaseModel):
    cable: int          # economic lifetime of cables (a)
    pipe: int           # economic lifetime of DH pipes (a)
    trafo: int          # economic lifetime of transformers (a)
    pump: int           # economic lifetime of DH pumps (a)
    hp: int             # economic lifetime of heat pumps (a)
    dh: int             # economic lifetime of DH connections (a)
    retrofit: int       # economic lifetime of retrofit measures (a)


class NetworkParams(BaseModel):
    par_max_e: int              # max additional parallel electric cables per edge
    u_max: float                # max voltage (V)
    u_min: float                # min voltage (V)
    u_mean: float               # nominal voltage (V)
    elec_coef: float            # √3 for three-phase power
    WtoMW: float                # unit conversion W → MW
    pow_fac_e: float            # electric power factor
    mu_e: float                 # electric simultaneity factor
    cop: float                  # coefficient of performance (heat pump)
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
    mu_dh: float                # DH simultaneity factor
    rho: float                  # DH fluid density (kg/m³)
    c_p: float                  # DH fluid specific heat capacity (J/(kg·K))
    zeta: float                 # DH pipe local loss coefficient
    g: float                    # gravitational acceleration (m/s²)
    costs: NetworkCosts
    beta: NetworkBeta
    delta: float                # discount rate for annuity calculation


# also add type dictionary mapping to SE units

class InputNetworkVertex(BaseModel):
    id: int
    name: Optional[str]
    load_h_mw: float # electric power demand in Megawatt (MW)
    load_e_mw: float # thermal power demand in Megawatt (MW)
    conspt_h_gwh_pa: float # electric energy demand in Gigawatt-hour per year (GWh/a)
    conspt_e_gwh_pa: float # thermal energy demand in Gigawatt (GWh/a)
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
    dh_cost_total: Optional[float] = None # total DH connection cost for cluster (M€): sum of dh_install + dh_connect
    hp_fix_cost_total: Optional[float] = None # total area-based HP installation cost for cluster (M€)
    hp_cost_fn_linear: Optional[tuple[float, float]] = None # (m, a): load-based HP cost [M€] = m*x + a
    hp_cost_fn_piecewise: Optional[tuple[float, float, float, float]] = None # (x_break, m1, b, m2): load-based HP cost [M€]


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
    diameter_dh_m: float # diameter of district heating pipe in Meter (m)
    maxv_m_per_s: float # maximal flow velocity in district heating pipe in Meter per Second (m/s)
    roughness_dh_mm: float # roughness of district heating pipe in Millimeter (mm)
    loss_coefficient_dh: float # loss coefficient of district heating pipe
    u_dh_w_per_mk: float # thermal transmittance of district heating pipe in Watt per Meter and Kelvin (W/(m*K))
    parallel_dh: int # number of existing district heating pipes
    no_dh: bool # true, if no district heating pipes are allowed


class InputGridNetwork(BaseModel):
    id: int
    name: Optional[str]
    vertices: List[InputNetworkVertex]
    edges: List[InputNetworkEdge]
