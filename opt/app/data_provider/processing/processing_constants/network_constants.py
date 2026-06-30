KWH_TO_GWH: float = 1e-6
GWH_TO_MWH: float = 1000.0
W_TO_MW: float = 1e-6
EUR_TO_MEUR: float = 1e-6

FULL_LOAD_HOURS_ELEC: float = 2000.0
FULL_LOAD_HOURS_HEAT: float = 1800.0
SIMULTANEITY_FACTOR: float = 1.0

NETWORK_VERTEX_DEFAULTS: dict = {
    "load_h_mw": 0.0,
    "load_e_mw": 0.0,
    "conspt_h_gwh_pa": 0.0,
    "conspt_e_gwh_pa": 0.0,
    "injection_elec": False,
    "injection_dh": False,
    "demand_node": False,
    "height_m_MSL": 405.0,
    "consumers_per_cluster": 0,
}

NETWORK_EDGE_DEFAULTS: dict = {
    "length_km": 0.001,
    "ohm_per_km": 0.225,
    "max_i_ka": 0.242,
    "parallel_elec": 1,
    "no_elec": False,
    "diameter_dh_m": 0.15,
    "maxv_m_per_s": 2.5,
    "roughness_dh_mm": 0.1,
    "loss_coefficient_dh": 0.0,
    "u_dh_w_per_mk": 0.379,
    "parallel_dh": 1,
    "no_dh": False,
}

SOURCE_VERTEX_DEFAULTS: dict = {
    "load_h_mw": 0.0,
    "load_e_mw": 0.0,
    "conspt_h_gwh_pa": 0.0,
    "conspt_e_gwh_pa": 0.0,
    "injection_elec": True,
    "injection_dh": True,
    "demand_node": False,
    "height_m_MSL": 405.0,
    "consumers_per_cluster": 0,
}

SOURCE_EDGE_DEFAULTS: dict = {
    "length_km": 0.001,
    "ohm_per_km": 0.0,
    "max_i_ka": 10.0,
    "parallel_elec": 1,
    "no_elec": False,
    "diameter_dh_m": 0.15,
    "maxv_m_per_s": 2.5,
    "roughness_dh_mm": 0.1,
    "loss_coefficient_dh": 0.0,
    "u_dh_w_per_mk": 0.379,
    "parallel_dh": 1,
    "no_dh": False,
}
