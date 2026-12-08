from app.data_models.input_grid_model import NetworkParams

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
    "parallel_dh": 1,
    "no_dh": False,
}

# Backbone trench pipes; cost_eur_per_m are placeholder prices
DN_CATALOG_BACKBONE: list[dict] = [
    {"name": "DN50", "diameter_m": 0.0545, "roughness_mm": 0.01, "u_w_per_mk": 0.315, "maxv_m_per_s": 1.4, "cost_eur_per_m": 749},
    {"name": "DN80", "diameter_m": 0.0825, "roughness_mm": 0.01, "u_w_per_mk": 0.374, "maxv_m_per_s": 1.8, "cost_eur_per_m": 1154},
    {"name": "DN100", "diameter_m": 0.1071, "roughness_mm": 0.01, "u_w_per_mk": 0.389, "maxv_m_per_s": 1.9, "cost_eur_per_m": 1418},
    {"name": "DN125", "diameter_m": 0.1325, "roughness_mm": 0.01, "u_w_per_mk": 0.434, "maxv_m_per_s": 2.0, "cost_eur_per_m": 1741},
    {"name": "DN150", "diameter_m": 0.1603, "roughness_mm": 0.01, "u_w_per_mk": 0.478, "maxv_m_per_s": 2.5, "cost_eur_per_m": 2059},
    {"name": "DN200", "diameter_m": 0.2101, "roughness_mm": 0.01, "u_w_per_mk": 0.499, "maxv_m_per_s": 3.3, "cost_eur_per_m": 2684},
    {"name": "DN350", "diameter_m": 0.3444, "roughness_mm": 0.01, "u_w_per_mk": 0.531, "maxv_m_per_s": 4.3, "cost_eur_per_m": 4495},
]

# House connection pipes; cost_eur_per_m are placeholder prices
DN_CATALOG_CLUSTER: list[dict] = [
    {"name": "DN25", "diameter_m": 0.0285, "roughness_mm": 0.01, "u_w_per_mk": 0.239, "maxv_m_per_s": 0.6, "cost_eur_per_m": 395, "service_connection": 6915 },
    {"name": "DN40", "diameter_m": 0.0431, "roughness_mm": 0.01, "u_w_per_mk": 0.290, "maxv_m_per_s": 1.0, "cost_eur_per_m": 610, "service_connection": 8848},
]

DN_ALL: dict[str, dict] = {d["name"]: d for d in DN_CATALOG_BACKBONE + DN_CATALOG_CLUSTER}

# Phase 3 candidates per edge role; pre-flow reference DNs in param.dn_reference
DN_CANDIDATES: dict[str, list[str]] = {
    'backbone': [d["name"] for d in DN_CATALOG_BACKBONE],
    'cluster':  [d["name"] for d in DN_CATALOG_CLUSTER],
    'source':   ["DN350"],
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
    "trafo_mw_0": 0.4,
    "lshp_mw_0": 0.0,
}

# artificial plant link; lossless, pipe data from DN catalog (set_edge_dn)
SOURCE_EDGE_DEFAULTS: dict = {
    "length_km": 0.001,
    "ohm_per_km": 0.0,
    "max_i_ka": 10.0,
    "parallel_elec": 1,
    "no_elec": False,
    "parallel_dh": 1,
    "no_dh": False,
}

NETWORK_PARAMS = {
    "par_max_e": 5,
    "u_max": 440,
    "u_min_inj": 435.0,
    "u_min": 360.0,
    "u_mean": 400.0,
    "elec_coef": 1.7320508075688772,
    "WtoMW": 1e-06,
    "pow_fac_e": 0.90,
    "mu_e": 1,  # 0.5,
    "cop": 3.0,     # air-to-water building heat pump
    "cop_dh": 3.9,  # central DH heat source (large-scale heat pump)
    "load_max_trafo": 0.63,
    "par_max_dh": 4,
    "p_max": 16,
    "p_min": 3,
    "p_inj": 12,
    "p_ret": 6,
    "bar_to_Pa": 100000.0,
    "T_max": 75,
    "T_ret": 45,
    "T_ext": 10,
    "pow_fac_dh": 0.9,
    "mu_dh": 1,  # 0.8,
    "rho": 983,
    "c_p": 4183,
    "zeta": 0,
    "g": 9.80665,
    "nu_dh": 4.74*10**-7,
    "eta_pump": 0.75,
    "delta_p_min": 1.0,
    "costs": {
        "cable": 0.300,
        "cable_hc": 0.300,
        "elec": 0.341,
        "heat": 0.143,
        "trafo": 0.127,
        "lshp": 1.00, #2.5
        "lshp_fix": 0, #11.85
        "hp": 0.04,
        "dh": 0.01,
        },
    "beta":{
        "cable": 50,
        "pipe": 30,
        "trafo": 45,
        "lshp": 30,
        "hp": 20,
        "dh_install": 25,
        "retrofit": 50,
        },
    "f_OM": {
        "cable": 0.002,
        "pipe": 0,
        "trafo": 0.02,
        "lshp": 0.03,
        "hp": 0.025,
        "dh_install": 0.02,
        "retrofit": 0,
    },
    "delta": 0.03,
    "dn_reference": {
        "backbone": {"reference": "DN80", "reference_flow": "DN200"},
        "cluster":  {"reference": "DN25",  "reference_flow": "DN40"},
        "source":   {"reference": "DN350", "reference_flow": "DN350"},
    },
    "hc_cost_by_length": False,  # default: house connections priced per building
}

DEFAULT_NETWORK_PARAMS = NetworkParams(**NETWORK_PARAMS)
