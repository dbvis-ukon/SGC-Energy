from app.constants.retrofit_defaults import PROCESSING_VALUE_MAP


# Calculation of reference values
def reference_values_calc_helper(data:dict) -> dict:
    # GEG A_N uses mean storey height h_G (floor to floor), not room height
    h_g = PROCESSING_VALUE_MAP["h_storey"]
    if "A_living" in data.keys() and data["A_living"] is not None:
        # Variant 2: back-calculate V_e from known living area
        a_use = 1.2 * data["A_living"]
        if h_g < 2.5 or h_g > 3.0:
            data["V_e"] = a_use / (1 / h_g - 0.04)
        else:
            data["V_e"] = a_use / 0.32
        data["A_use"] = a_use
        data["A_NFA"] = 1.1 * data["A_living"]
    else:
        # Variant 1: compute from V_e
        if h_g < 2.5 or h_g > 3.0:
            data["A_use"] = (1 / h_g - 0.04) * data["V_e"]
        else:
            data["A_use"] = 0.32 * data["V_e"]
        data["A_NFA"] = 1.1/1.2 * data["A_use"]
        data["A_living"] = data["A_NFA"]/1.1

    if data["n_f"] <= 3:
        data["V"] = 0.76 * data["V_e"]
    else:
        data["V"] = 0.8 * data["V_e"]
    return data
