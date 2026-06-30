from app.data_models.input_grid_model import NetworkParams

NETWORK_PARAMS = {
    "par_max_e": 10,
    "u_max": 440,
    "u_min": 360.0,
    "u_mean": 400.0,
    "elec_coef": 1.7320508075688772,
    "WtoMW": 1e-06,
    "pow_fac_e": 0.95,
    "mu_e": 1,  # 0.5,
    "cop": 2.8, # air to water heat pump
    "load_max_trafo": 0.63,
    "par_max_dh": 4,
    "p_max": 10,
    "p_min": 2,
    "p_inj": 9,
    "p_ret": 3,
    "bar_to_Pa": 100000.0,
    "T_max": 75,
    "T_ret": 55,
    "T_ext": 10,
    "pow_fac_dh": 0.9,
    "mu_dh": 1,  # 0.8,
    "rho": 960,
    "c_p": 4160,
    "zeta": 0,
    "g": 9.80665,
    "costs": {
        "cable": 0.3,
        "cable_hc": 0.3,
        "pipe": 2.5,
        "pipe_hc": 0.5,
        "elec": 0.3,
        "heat": 0.1,
        "trafo": 0.04,
        "pump": 0.198816,
        "hp": 0.04,
        "dh": 0.01
        },
    "beta":{
        "cable": 25,
        "pipe": 20,
        "trafo": 20,
        "pump": 15,
        "hp": 15,
        "dh": 15,
        "retrofit": 50,
        },
    "delta": 0.00
}

DEFAULT_NETWORK_PARAMS = NetworkParams(**NETWORK_PARAMS)
