import math
import copy
import warnings

from app.data_models.retrofit_model import *
from app.opt_solver.retrofit_math_model.parameter_values.default_param_retrofit import get_retrofit_param
from app.opt_solver.retrofit_math_model.parameter_values.test_houses import get_test_house,get_retrofit_data
from app.helper.helper_functions import deep_update_dict

RETROFIT_MEASURES = {
    'envl': {
        'roof': False,
        'ext_wall': False,
        'basem_wall': False,
        'floor': False,
        'window': False,
        'roof_window': False,
        'door': False
        },
    'other': {
        'h_peri': False,
        'hydr': False,
        'archi': False,
        'scaff': False,
        'cons': False,
        }
    }

def U_calc_retrofit(hdata:InputHouseData, rdata: RetrofitData) -> RetrofitData:
    house_data = hdata.model_dump()
    retrofit_data = rdata.model_dump()

    for e in retrofit_data["envl"].keys():
        if retrofit_data["envl"][e]["U"] is not None:
            continue
        if e == "roof":
            retrofit_data["envl"][e]["U"] = (retrofit_data["envl"][e]["d"]/retrofit_data["envl"][e]["lam"])**-1
        elif e == "ext_wall" or e == "basem_wall" or e == "floor":
            R_0 = house_data["envl"][e]["U"]**-1 if house_data["envl"][e]["U"] != 0 else 0
            retrofit_data["envl"][e]["U"] = (R_0 +
                                             retrofit_data["envl"][e]["d"]/retrofit_data["envl"][e]["lam"])**-1
    return RetrofitData(**retrofit_data)

def define_retrofit_measures(hdata: InputHouseData, rdata: RetrofitData,
                             rmdata: RetrofitMeasureSelection) -> InputHouseData:
    house_data = hdata.model_dump()
    retrofit_data = rdata.model_dump()

    if rmdata is None:
        merged = deep_update_dict(house_data, retrofit_data)
        return InputHouseData(**merged)

    rm_data = rmdata.model_dump()

    A_envl = sum(house_data["envl"][e]["A"]["total"] for e in house_data["envl"].keys())
    U_TB_new = retrofit_data["U_TB"]
    n_50_new = retrofit_data["n_50"]
    q_50_new = retrofit_data["q_50"]
    for e in retrofit_data["envl"].keys():
        if not rm_data["envl"][e]:
            retrofit_data["envl"][e] = house_data["envl"][e]
            lam = house_data["envl"][e]["A"]["total"] / A_envl
            retrofit_data["U_TB"] += lam * (house_data["U_TB"] - U_TB_new)
            if n_50_new is not None and house_data["n_50"] is not None:
                retrofit_data["n_50"] += lam * (house_data["n_50"] - n_50_new)
            elif q_50_new is not None and house_data["q_50"] is not None:
                retrofit_data["q_50"] += lam * (house_data["q_50"] - q_50_new)
            else:
                raise ValueError("Neither q_50 nor n_50 defined!")

    if not rm_data["other"]["h_peri"]:
        for key, _ in retrofit_data["h"].items():
            if key != "f_hydr" and key != "delta_temp_ce":
                retrofit_data["h"][key] = house_data["h"][key]
        for key in retrofit_data["w"].keys():
            retrofit_data["w"][key] = house_data["w"][key]

    if not rm_data["other"]["hydr"]:
        retrofit_data["h"]["f_hydr"] = house_data["h"]["f_hydr"]

    if not rm_data["other"]["hydr"] and not rm_data["other"]["h_peri"]:
        retrofit_data["h"]["delta_temp_ce"] = house_data["h"]["delta_temp_ce"]

    merged = deep_update_dict(house_data, retrofit_data)
    return InputHouseData(**merged)

# Check whether retrofit data shall be used or not
def use_retrofit_data(hdata: InputHouseData, rdata: RetrofitData,
                      rmdata: RetrofitMeasureSelection) -> InputHouseData:
    if rdata is None:
        return hdata
    rdata_U = U_calc_retrofit(hdata, rdata)
    return define_retrofit_measures(hdata, rdata_U, rmdata)

# Calculation of reference values
def reference_values_calc_helper(data:dict) -> dict:
    if "A_living" in data.keys() and data["A_living"] is not None:
        # Variant 2: back-calculate V_e from known living area
        a_use = 1.2 * data["A_living"]
        if data["h_room"] < 2.5 or data["h_room"] > 3.0:
            data["V_e"] = a_use / (1 / data["h_room"] - 0.04)
        else:
            data["V_e"] = a_use / 0.32
        data["A_use"] = a_use
        data["A_NFA"] = 1.1 * data["A_living"]
    else:
        # Variant 1: compute from V_e
        if data["h_room"] < 2.5 or data["h_room"] > 3.0:
            data["A_use"] = (1/data["h_room"]- 0.04) * data["V_e"]
        else:
            data["A_use"] = 0.32 * data["V_e"]
        data["A_NFA"] = 1.1/1.2 * data["A_use"]
        data["A_living"] = data["A_NFA"]/1.1

    if data["n_f"] <= 3:
        data["V"] = 0.76 * data["V_e"]
    else:
        data["V"] = 0.8 * data["V_e"]
    return data

def reference_values_calc(hdata: InputHouseData) -> HouseDataWithRefVal:
    house_data = hdata.model_dump()
    house_data = reference_values_calc_helper(house_data)
    house_data["A_NFA_hu_av"] = house_data["A_NFA"] / house_data["n_hu"]
    return HouseDataWithRefVal(**house_data)

def Q_el_b_calc(hdata: HouseDataWithRefVal, mparam: MonthsData) -> HouseDataWithElNeed:
    house_data = hdata.model_dump()
    months = mparam.model_dump()

    house_data["Q_el_b"] = {}
    for m in months["days"].keys():
        house_data["Q_el_b"][m] = months["days"][m] * house_data["q_el_b"] * house_data["A_NFA"] * 0.001

    house_data["Q_el_b_year"] = sum(house_data["Q_el_b"][m] for m in months["days"].keys())
    house_data["Q_el_b_year_per_sqm"] = house_data["Q_el_b_year"] / house_data["A_NFA"]
    return HouseDataWithElNeed(**house_data)



def interp_solar(solar_orient: dict, beta: float) -> float:
    """Linearly interpolate solar irradiance for a given inclination from the available degree keys."""
    keys = sorted(float(k[:-1]) for k in solar_orient.keys())
    beta = max(keys[0], min(keys[-1], beta))
    for i in range(len(keys) - 1):
        k0, k1 = keys[i], keys[i + 1]
        if k0 <= beta <= k1:
            t = (beta - k0) / (k1 - k0)
            return solar_orient[f"{int(k0)}°"] + t * (solar_orient[f"{int(k1)}°"] - solar_orient[f"{int(k0)}°"])
    return solar_orient[f"{int(keys[-1])}°"]


def f_incl_area(f_incl, A_total, orientation: None | dict  = None) -> float:
    """Return f_incl * A_total (effective), handling both scalar and per-orientation dict."""
    if isinstance(f_incl, dict):
        if orientation is not None:
            return sum(f_incl.get(o, 1.0) * a for o, a in orientation.items())
        else:
            return 0
    else:
        return f_incl * A_total


# Calculation of heat transfer coefficient for transmission
def H_T_calc(hdata: HouseDataWithElNeed, TB_FX: bool = False ) -> HouseDataWithTransmission:
    house_data = hdata.model_dump()
    envl = house_data["envl"].keys()

    house_data["H_T"] = sum(
        f_incl_area(house_data["envl"][e]["f_incl"], house_data["envl"][e]["A"]["total"],orientation = house_data["envl"][e]["A"]["orientation"]) * house_data["envl"][e]["U"]
        + house_data["envl"][e]["A"]["total"] * house_data["U_TB"]
        for e in envl)
    house_data["H_T_TB"] = sum(house_data["envl"][e]["A"]["total"] * house_data["U_TB"] for e in envl)
    if TB_FX:
        house_data["H_T_FX"] = sum(
            (f_incl_area(house_data["envl"][e]["f_incl"],house_data["envl"][e]["A"]["total"],orientation = house_data["envl"][e]["A"]["orientation"]) * house_data["envl"][e]["U"]
             + house_data["envl"][e]["A"]["total"] * house_data["U_TB"])
            * house_data["envl"][e]["F_X"] for e in envl)
    else:
        house_data["H_T_FX"] = sum(
            f_incl_area(house_data["envl"][e]["f_incl"], house_data["envl"][e]["A"]["total"],orientation = house_data["envl"][e]["A"]["orientation"])
            * house_data["envl"][e]["U"] * house_data["envl"][e]["F_X"] for e in envl) + house_data["H_T_TB"]
    if all(house_data["envl"][e]["F_X_time"] is not None for e in envl):
        house_data["H_T_FXtime"] = sum(
            f_incl_area(house_data["envl"][e]["f_incl"],house_data["envl"][e]["A"]["total"],orientation = house_data["envl"][e]["A"]["orientation"])
            * house_data["envl"][e]["U"] * house_data["envl"][e]["F_X_time"] for e in envl) + house_data["H_T_TB"]
    else:
        house_data["H_T_FXtime"] = house_data["H_T_FX"]
    return HouseDataWithTransmission(**house_data)

# Calculation of heat transfer coefficient by ventilation
def f_win_seas(theta_e):
    return 0.04 * theta_e + 0.8

def H_V_calc(hdata: HouseDataWithTransmission,rparam: RetrofitParameters,mparam:MonthsData) -> HouseDataWithVentilation:
    house_data = hdata.model_dump()
    retrofit_param = rparam.model_dump()
    months = mparam.model_dump()

    # house_data["n_50"] = (house_data["n_50_orig"] - sum(house_data[e]["A"]["total"]
    #                                                      * retrofit_data[e]["neu"] for e in envl) / house_data["A"]["env"] *
    #                        (house_data["n_50_orig"] - house_data["n_50_neu"]))

    if house_data["n_50"] is None:
        house_data["n_50"] = house_data["q_50"] * sum([house_data["envl"][e]["A"]["total"]
                                                       for e in house_data["envl"].keys()]) / house_data["V"]

    house_data["n_inf"] = house_data["n_50"] * retrofit_param["e"]*retrofit_param["f_ATD"]
    #house_data["n_inf"] = 0.2 # Tabula Value
    house_data["H_Vinf"] = house_data["n_inf"] * house_data["V"] * retrofit_param["c_pa_vol"]
    if retrofit_param["n_use"] < 1.2:
        delta_n_win = max(0, (retrofit_param["n_use"] - (retrofit_param["n_use"] - 0.2) * house_data["n_inf"]) - 0.1)
    else:
        delta_n_win = max(0, retrofit_param["n_use"] - house_data["n_inf"] - 0.1)
    house_data["n_win"] = retrofit_param["n_win_min"] + delta_n_win * retrofit_param["t_use"]/24
    house_data["n_winmth"] = {}
    house_data["H_Vwin_con"] = house_data["n_win"] * house_data["V"] * retrofit_param["c_pa_vol"]
    house_data["H_Vwin"] = {}
    for m,t in months["temp"].items():
        house_data["n_winmth"][m] = house_data["n_win"] * f_win_seas(t)
        house_data["H_Vwin"][m] = house_data["n_winmth"][m] * house_data["V"] * retrofit_param["c_pa_vol"]

    house_data["H_V"] = {}
    for m in months["temp"].keys():
        house_data["H_V"][m] = house_data["H_Vinf"] + house_data["H_Vwin"][m]
    return HouseDataWithVentilation(**house_data)

# Calculation of reference temperature
def temp_calc(hdata: HouseDataWithVentilation,rparam: RetrofitParameters, mparam: MonthsData) -> HouseDataWithTemp:
    house_data = hdata.model_dump()
    retrofit_param = rparam.model_dump()
    months = mparam.model_dump()

    house_data["C_eff"] = retrofit_param["C_eff_light"] * house_data["A_NFA"]
    house_data["tau"] = house_data["C_eff"] / (
                house_data["H_T_FXtime"] + house_data["H_Vinf"] + house_data["H_Vwin_con"])
    house_data["Phi_h_max"] = house_data["H_T_FXtime"] * (retrofit_param["temp_i_h_min"] - retrofit_param["temp_e_min"]) + \
                                    0.5 * (house_data["H_Vinf"] + house_data["H_Vwin_con"]) * (retrofit_param["temp_i_h_min"] - retrofit_param["temp_e_min"])
    house_data["a_ph"] = 0.25+0.2 * math.atan((house_data["A_NFA_hu_av"]-100)/50)
    house_data["f_ph"] = 0.8 * (1 - math.exp(-house_data["Phi_h_max"]/(house_data["A_NFA"]*35))) * house_data["a_ph"]**2

    if house_data["n_hu"] > 2:  # DIN V 18599-10 Tab 4 Fußnote b
        house_data["f_RH"] = 0.13 * (24 - house_data["h"]["t_op_day"]) / 24 * math.exp(
            -house_data["tau"] / 250) * house_data["f_adapt"]
    else:
        house_data["f_RH"] = 0.26 * (24 - house_data["h"]["t_op_day"]) / 24 * math.exp(-house_data["tau"] / 250) * house_data["f_adapt"]

    house_data["temp_ih"] = {}
    house_data["temp_iRH"] = {}
    # house_data["temp_u"] = {}
    for m,t in months["temp"].items():
        house_data["temp_iRH"][m] = max(
            retrofit_param["temp_i_h_targ"] + house_data["delta_temp_EMS"] - house_data["f_RH"] * (
                        retrofit_param["temp_i_h_targ"] - t),
            retrofit_param["temp_i_h_targ"] - retrofit_param["delta_temp_iRH"] * (24 - house_data["h"]["t_op_day"])/24)
        house_data["temp_ih"][m] = house_data["temp_iRH"][m] - house_data["f_ph"]*(house_data["temp_iRH"][m] - t)
        # house_data["temp_u"][m] = house_data["temp_ih"][m] - retrofit_param["F_X"]*(house_data["temp_ih"][m] - t)
    return HouseDataWithTemp(**house_data)


# Calculation of solar heat gains/losses
def Q_S_opak_aux(house_data, retrofit_param, solar_param, orientation, e, m, sink=True):
    ret = 0
    orientation = solar_param["Jan"].keys()
    beta_e = house_data["envl"][e]["beta"]
    for o in orientation:
        if o not in house_data["envl"][e]['A']["orientation"].keys():
            continue
        beta = beta_e[o] if isinstance(beta_e, dict) else beta_e
        I_S = interp_solar(solar_param[m][o], beta)
        F_f = house_data["envl"][e]["F_f"]
        F = F_f[o] if isinstance(F_f, dict) else F_f
        temp = retrofit_param["alpha"] * I_S - F * retrofit_param["h_r"] * retrofit_param["delta_temp_er"]
        if temp > 0 and not sink:
            ret += retrofit_param["R_se"] * house_data["envl"][e]["U"] * house_data["envl"][e]["A"]["orientation"][o] * temp * 24
        if temp < 0 and sink:
            ret += -1 * retrofit_param["R_se"] * house_data["envl"][e]["U"] * house_data["envl"][e]["A"]["orientation"][o] * temp * 24
    return ret

def Q_S_calc(hdata: HouseDataWithTemp, rparam: RetrofitParameters, sparam: Months, mparam: MonthsData) -> HouseDataWithSolar:
    house_data = hdata.model_dump()
    retrofit_param = rparam.model_dump()
    months = mparam.model_dump()
    solar_param = sparam.model_dump()
    orientation = solar_param["Jan"].keys()

    house_data["Q_S_tr"] = {}
    for w in ["window", "roof_window"]:
        house_data["envl"][w]["g_eff"] = retrofit_param['F_S']*retrofit_param['F_W']*retrofit_param['F_V']*house_data["envl"][w]['g']

    beta_w  = house_data["envl"]["window"]["beta"]
    beta_rw = house_data["envl"]["roof_window"]["beta"]
    for m,d in months["days"].items():
        house_data["Q_S_tr"][m] = 1/1000 * 24 * retrofit_param['F_g'] * house_data["envl"]['window']["g_eff"] * \
                                    sum(house_data["envl"]['window']["A"]["orientation"][o] *
                                        interp_solar(solar_param[m][o], beta_w[o] if isinstance(beta_w, dict) else beta_w)
                                        for o in orientation if o != "horizontal") * d
        house_data["Q_S_tr"][m] += 1/1000 * 24 * retrofit_param['F_g'] * house_data["envl"]['roof_window']["g_eff"] * \
                                    sum(house_data["envl"]['roof_window']["A"]["orientation"][o] *
                                        interp_solar(solar_param[m][o], beta_rw[o] if isinstance(beta_rw, dict) else beta_rw)
                                        for o in orientation if o != "horizontal") * d
        #+ house_data['window']["A"]["horizontal"] * solar_param[m]["horizontal"]['0°']))*months["days"][m]

    house_data["Q_S_opak_sink"] = {}
    house_data["Q_S_opak_source"] = {}
    opak_all = [e for e in house_data["envl"] if e not in ["window", "roof_window"]]
    opak_ext = [e for e in opak_all if house_data["envl"][e]["loc_therm"] == "ext"]
    for e in opak_all:
        house_data["envl"][e]["Q_S_opak_sink"] = {}
        house_data["envl"][e]["Q_S_opak_source"] = {}
    for m,d in months["days"].items():
        for e in opak_ext:
            house_data["envl"][e]["Q_S_opak_sink"][m] = Q_S_opak_aux(house_data, retrofit_param, solar_param, orientation, e, m,
                                                             sink=True) * d
            house_data["envl"][e]["Q_S_opak_source"][m] = Q_S_opak_aux(house_data, retrofit_param, solar_param, orientation, e,
                                                               m, sink=False) * d
        for e in [e for e in opak_all if e not in opak_ext]:
            house_data["envl"][e]["Q_S_opak_sink"][m] = 0
            house_data["envl"][e]["Q_S_opak_source"][m] = 0
        house_data["Q_S_opak_sink"][m] = 1 / 1000 * sum(
            house_data["envl"][e]["Q_S_opak_sink"][m] for e in opak_all)
        house_data["Q_S_opak_source"][m] = 1 / 1000 * sum(
            house_data["envl"][e]["Q_S_opak_source"][m] for e in opak_all)

    return HouseDataWithSolar(**house_data)

# calculation of heat losses and gains and balanced heat energy for heating
def eta_calc(house_data, retrofit_param, months):
    eta = {}
    a = retrofit_param["a_0"] + house_data["tau"] / retrofit_param["tau_0"]
    Q_source = house_data["Q_source"]
    Q_sink = house_data["Q_sink"]
    for m in months['days'].keys():
        # Eq. 147 note: η = 0 if Q_sink = 0
        if Q_sink[m] <= 0:
            eta[m] = 0.0
            continue
        gamma = Q_source[m] / Q_sink[m]
        # Eq. 144/145: utilization factor
        if abs(gamma - 1.0) < 1e-9:
            eta_m = a / (a + 1)                                # Eq. 145: γ = 1
        else:
            eta_m = (1 - gamma**a) / (1 - gamma**(a + 1))     # Eq. 144: γ ≠ 1
        # Eq. 148 (6.7.4): limit utilization factor for heating balance
        if 1 - eta_m * gamma < 0.01:
            eta_m = 1.0 / gamma
        eta[m] = eta_m
    return eta

def Q_h_b_calc(hdata: HouseDataWithSolar ,rparam: RetrofitParameters,mparam:MonthsData) -> HouseDataWithHNeed:
    house_data = hdata.model_dump()
    retrofit_param = rparam.model_dump()
    months = mparam.model_dump()

    for q in ["Q_T_sink", "Q_V_sink", "Q_sink"]:
        house_data[q] = {}
    for m,t in months["temp"].items():
        house_data["Q_T_sink"][m] = 1/1000 * house_data["H_T_FX"] * (house_data["temp_ih"][m] - t) * 24 * months["days"][m]
        house_data["Q_V_sink"][m] = 1/1000 * house_data["H_V"][m] * (house_data["temp_ih"][m] - t) * 24 * months["days"][m]
        house_data["Q_sink"][m] = house_data["Q_T_sink"][m] + house_data["Q_V_sink"][m] + house_data["Q_S_opak_sink"][m]

    house_data["Q_I_source_RB"] = {}
    house_data["Q_I_source_h"] = {}
    for m,d in months["days"].items():
        house_data["Q_I_source_RB"][m] = 1 / 1000 * house_data["q_I"] * house_data['A_NFA'] * d
        house_data["Q_I_source_h"][m] = 0

    house_data["Q_source"] = {}
    for m in months["days"].keys():
        house_data["Q_source"][m] = house_data["Q_S_tr"][m] + house_data["Q_I_source_RB"][m] + house_data["Q_I_source_h"][m] + house_data["Q_S_opak_source"][m]
    house_data["Q_source0"] =  copy.deepcopy(house_data["Q_source"])


    house_data["Q_h_b"] = {}
    house_data["eta"] = eta_calc(house_data,retrofit_param,months)
    house_data["eta0"] = copy.deepcopy(house_data["eta"])
    for m in months["days"].keys():
        Q_h_b_m = house_data["Q_sink"][m] - house_data["eta"][m]*house_data["Q_source"][m]
        house_data["Q_h_b"][m] = Q_h_b_m if Q_h_b_m > 1.0 else 0.0
    house_data["Q_h_b0"] = copy.deepcopy(house_data["Q_h_b"])
    return HouseDataWithHNeed(**house_data)

# calculation of heating times
def t_h_calc(hdata: HouseDataWithHNeed,rparam: RetrofitParameters,mparam: MonthsData) -> HouseDataWithHNeed:
    house_data = hdata.model_dump()
    retrofit_param = rparam.model_dump()
    months = mparam.model_dump()

    house_data["h"]["beta_h_use"] = {}
    house_data["h"]["t_h"] = {}
    house_data["h"]["t_h_op_day"] = {}
    house_data["h"]["f_L_RH"] = {}
    house_data["h"]["d_h_op"] = {}
    house_data["h"]["t_h_op"] = {}

    for m,d in months["days"].items():
        house_data["h"]["beta_h_use"][m] = (house_data["Q_h_b"][m]/d)/(1/1000*house_data["Phi_h_max"]*24)
        if house_data["h"]["beta_h_use"][m] <= retrofit_param["beta_h_lim"]:
            house_data["h"]["t_h"][m] = d * 24 * house_data["h"]["beta_h_use"][m]/retrofit_param["beta_h_lim"]
        else:
            house_data["h"]["t_h"][m] = d * 24
        if house_data["n_hu"] > 2:
            house_data["h"]["f_L_RH"][m] = min(1,1 - (retrofit_param["temp_RH_lim"] - months["temp"][m]) / (
                    retrofit_param["temp_RH_lim"] - retrofit_param["temp_e_min"]))
        else:
            house_data["h"]["f_L_RH"][m] = 1
        house_data["h"]["t_h_op_day"][m] = 24 - house_data["h"]["f_L_RH"][m] * (24 - house_data["h"]["t_op_day"])
        house_data["h"]["d_h_op"][m] = (365 - retrofit_param["f_L_WE"]*(365 - retrofit_param["d_op_a"]))/365 * house_data["h"]["t_h"][m]/24
        house_data["h"]["t_h_op"][m] = house_data["h"]["t_h_op_day"][m] * house_data["h"]["d_h_op"][m]
    return HouseDataWithHNeed(**house_data)


# calculation of domestic hot water energy need
def Q_w_b_calc(hdata: HouseDataWithHNeed,rparam: RetrofitParameters,mparam: MonthsData) -> HouseDataWithDHWNeed:
    house_data = hdata.model_dump()
    retrofit_param = rparam.model_dump()
    months = mparam.model_dump()

    house_data["Q_w_b"] = {}
    house_data["Q_w_ce"] = {}
    if house_data["w"]["Q_w_b_fixed"] is None:
        house_data["w"]["Q_w_b_day"] = retrofit_param["f_tap"] * max(16.5 - (house_data["A_NFA_hu_av"] * 0.05), 8.5)/365 * house_data["A_NFA"]
    else:
        house_data["w"]["Q_w_b_day"] = house_data["w"]["Q_w_b_fixed"]/365 * house_data["A_NFA"]
    for m,d in months["days"].items():
        house_data["Q_w_b"][m] = house_data["w"]["Q_w_b_day"]  * d
        house_data["Q_w_ce"][m] = 0.0
    return HouseDataWithDHWNeed(**house_data)

# calculation of domestic hot water distribution losses
def Q_w_d_i_calc(U,L,temp_w_av,temp_I,t_op_day):
    return 1/1000 * U * L * (temp_w_av - temp_I) * t_op_day

def Q_w_d_calc(hdata: HouseDataWithDHWNeed,rparam: RetrofitParameters,mparam: MonthsData) -> HouseDataWithDHWDistribution:
    house_data = hdata.model_dump()
    retrofit_param = rparam.model_dump()
    months = mparam.model_dump()

    house_data["Q_w_d"] = {}
    house_data["Q_w_d_tot"] = {}
    house_data["Q_I_w_d"] = {}
    house_data["w"]["z"] = min(24,max(10+1/(0.07+50/house_data["A_NFA"]),16) if house_data["n_hu"] > 2 else 10+1/(0.07+50/house_data["A_NFA"]))
    house_data["w"]["t_op_day"] = house_data["w"]["z"] if house_data["w"]["circulation"] == "with_c" else 24
    house_data["w"]["temp_w_av"] = {}
    house_data["w"]["L"] = {"D": house_data["w"]["c"]["c2"]*(house_data["A_NFA"]/house_data["n_f"])**house_data["w"]["c"]["c3"],
                            "V": house_data["w"]["c"]["c5"]*house_data["A_NFA"]**house_data["w"]["c"]["c6"],
                            "C": house_data["w"]["c"]["c8"]*house_data["A_NFA"]**house_data["w"]["c"]["c9"]}


    for i in house_data["w"]["U"].keys():
        house_data["w"]["temp_w_av"][i] = {"with_c": retrofit_param["temp_w_av"],
                                           "wo_c": 25 * house_data["w"]["U"][i] ** (-0.2),
                                           #"decentral": 20 * house_data["w"]["U"][i] ** (-0.2)
                                           }

    temp_I = {"unheated": retrofit_param["temp_i_unheated"],"heated": retrofit_param["temp_i_heated"]} #temp_I = (1-1/house_data["n"]["G"]) *house_data["temp_ih"] + 1/house_data["n"]["G"] * retrofit_param["temp_w_u"] if house_data["w"]["Netztyp"] == 2 else house_data["temp_ih"]

    circ = house_data["w"]["circulation"]
    t_op = house_data["w"]["t_op_day"]

    if circ not in ["with_c","wo_c"]:
        warnings.warn(f"DHW circulation type not yet implemented: {circ}", "DHW circulation type set to 'with_cirulation'")
        circ = "with_c"

    for z in ["heated", "unheated"]:
        house_data["Q_w_d"][z] = {}
        for i in house_data["w"]["U"].keys():
            U_i = house_data["w"]["U"][i]
            L_i = house_data["w"]["L"][i]
            theta_wo_c = house_data["w"]["temp_w_av"][i]["wo_c"]
            if i == "C" or circ == "wo_c":
                # Sec. 6.3.2.3: SL always full length; D/V halved if wo_c
                L_act = L_i if i == "C" else 0.5 * L_i
                t_act, theta_act, L_idl, t_idl = 24, theta_wo_c, 0.0, 0.0
            else:  # with_c for D and V
                L_act = L_i
                t_act, theta_act = t_op, house_data["w"]["temp_w_av"][i][circ]
                L_idl, t_idl = 0.5 * L_i, 24 - t_op
            house_data["Q_w_d"][z][i] = {}
            for m, d in months["days"].items():
                Q = Q_w_d_i_calc(U_i, L_act, theta_act, temp_I[z], t_act)
                if t_idl:
                    Q += Q_w_d_i_calc(U_i, L_idl, theta_wo_c, temp_I[z], t_idl)
                house_data["Q_w_d"][z][i][m] = Q * d

    for m in months["days"].keys():
        if house_data["w"]["net_type"] == 1:
            if house_data["w"]["storage_zone"] == "unheated" or house_data["w"]["generator_zone"] == "unheated":
                house_data["Q_w_d_tot"][m] = sum(
                    house_data["Q_w_d"]["heated"][i][m] for i in ["V", "C"]) + house_data["Q_w_d"]["unheated"]["D"][m]
                house_data["Q_I_w_d"][m] = sum(house_data["Q_w_d"]["heated"][i][m] for i in ["V", "C"])
            else:
                house_data["Q_w_d_tot"][m] = sum(house_data["Q_w_d"]["heated"][i][m] for i in house_data["w"]["U"].keys())
                house_data["Q_I_w_d"][m] = house_data["Q_w_d_tot"][m]
        elif house_data["w"]["net_type"] == 2:
            house_data["Q_w_d_tot"][m] = sum(house_data["Q_w_d"]["heated"][i][m] for i in house_data["w"]["U"].keys())
            house_data["Q_I_w_d"][m] = house_data["Q_w_d_tot"][m]
    return HouseDataWithDHWDistribution(**house_data)

def Q_w_s_calc(hdata: HouseDataWithDHWDistribution, rparam:RetrofitParameters, mparam: MonthsData) -> HouseDataWithDHWStorage:
    house_data = hdata.model_dump()
    retrofit_param = rparam.model_dump()
    months = mparam.model_dump()

    # house_data["w"]["Q_w_b_day"] = 4.546161290322581 #21.542464285714285
    # retrofit_param["temp_s_av"] = 50

    house_data["w"]["f_N"] = 1.85 * house_data["n_hu"]**(-0.42)  # Eq. 35
    house_data["w"]["V_s"] = (house_data["w"]["Q_w_b_day"] * house_data["w"]["f_N"] * 860) / ((retrofit_param["temp_s_av"] - retrofit_param["temp_C"]) * house_data["w"]["nu_s"])

    if house_data["w"]["storage_age"] < 1978:
        house_data["w"]["Q_s_PO_day"] = 0.4 + 0.27 * house_data["w"]["V_s"] ** 0.5
    elif 1978 <= house_data["w"]["storage_age"] <= 1986:
        house_data["w"]["Q_s_PO_day"] = 0.4 + 0.08 * house_data["w"]["V_s"] ** 0.6
    elif 1987 <= house_data["w"]["storage_age"] <= 1994:
        house_data["w"]["Q_s_PO_day"] = 0.4 + 0.1 * house_data["w"]["V_s"] ** 0.6
    elif 1994 < house_data["w"]["storage_age"]:
        if house_data["w"]["V_s"] <= 1000:
            house_data["w"]["Q_s_PO_day"] = 0.8 + 0.02 * house_data["w"]["V_s"] ** 0.77
        else:
            house_data["w"]["Q_s_PO_day"] = 0.5 + 0.39 * house_data["w"]["V_s"] ** 0.35

    if house_data["w"]["circulation"] == "with_c":
        temp_s_av = retrofit_param["temp_s_av"]
    else:
        temp_s_av = retrofit_param["temp_s_av"] - 5

    house_data["Q_w_s"] = {}
    house_data["Q_I_w_s"] = {}
    for m,d in months["days"].items():

        if house_data["w"]["storage_zone"] == "unheated":
            temp_I = retrofit_param["temp_i_unheated"]
        elif house_data["w"]["storage_zone"] == "heated":
            temp_I = house_data["temp_ih"][m]
        
        house_data["Q_w_s"][m] = retrofit_param["f_con"] * (temp_s_av - temp_I) / 45 * house_data["w"]["Q_s_PO_day"] * d
        if house_data["w"]["storage_zone"] == "unheated":
            house_data["Q_I_w_s"][m] = 0
        else:
            house_data["Q_I_w_s"][m] = house_data["Q_w_s"][m]
    return HouseDataWithDHWStorage(**house_data)

def Q_I_w_calc(hdata: HouseDataWithDHWStorage,mparam:MonthsData) -> HouseDataWithDHWGains:
    house_data = hdata.model_dump()
    months = mparam.model_dump()

    house_data["Q_I_w"] = {}
    house_data["Q_I_w_gen"] = {}
    for m in months["days"].keys():
        house_data["Q_I_w_gen"][m] = 0 # we want the generation independent of the energy need
        house_data["Q_I_w"][m] = house_data["Q_I_w_d"][m] + house_data["Q_I_w_s"][m] + house_data["Q_I_w_gen"][m]
    return HouseDataWithDHWGains(**house_data)

# calculation of heat losses by heat transfer from radiator
def Q_h_ce_calc(hdata: HouseDataWithDHWGains,mparam: MonthsData) -> HouseDataWithHTransfer:
    house_data = hdata.model_dump()
    months = mparam.model_dump()

    house_data["Q_h_ce"] = {}
    for m,t in months["temp"].items():
        house_data["Q_h_ce"][m] = house_data["Q_h_b"][m]*(house_data["h"]["delta_temp_ce"]/(house_data["temp_ih"][m] - t))
    return HouseDataWithHTransfer(**house_data)

# calculation of heat losses by distribution
def Q_h_d_calc(hdata: HouseDataWithHTransfer, rparam: RetrofitParameters,mparam: MonthsData) -> HouseDataWithHDistribution:
    house_data = hdata.model_dump()
    retrofit_param = rparam.model_dump()
    months = mparam.model_dump()

    house_data["Q_h_d"] = {}
    house_data["Q_h_d_tot"] = {}
    house_data["Q_I_h_d"] = {}

    if house_data["h"]["net_type"] == "IIa" or house_data["h"]["net_type"] == "III":
        house_data["h"]["L"] = {
            "D": house_data["h"]["c"]["c1"] + house_data["h"]["c"]["c2"] * (house_data["A_NFA"]/house_data["n_f"]) ** house_data["h"]["c"]["c3"],
            "V": house_data["h"]["c"]["c5"] * house_data["A_NFA"] ** house_data["h"]["c"]["c6"],
            "C": house_data["h"]["c"]["c7"] * house_data["A_NFA"] ** house_data["h"]["c"]["c8"]}

    house_data["h"]["beta_h_d"] = {}
    for m in months["days"].keys():
        house_data["h"]["beta_h_d"][m] = (house_data["Q_h_b"][m] + house_data["Q_h_ce"][m])/ (
                    1/1000*house_data["Phi_h_max"] *
                    house_data["h"]["t_h_op"][m]) * house_data["h"]["f_hydr"] if house_data["h"]["t_h_op"][m] != 0 else 0

    house_data["h"]["temp_hc_av"] = {}
    for m in months["days"].keys():
        house_data["h"]["temp_hc_av"][m] = 0.5 * (((house_data["h"]["temp_S"] - retrofit_param["temp_i_h_targ"]) *
                                                   house_data["h"]["beta_h_d"][m] ** (1 / house_data["h"]["n"]) +
                                                   retrofit_param["temp_i_h_targ"]) +
                                                  ((house_data["h"]["temp_R"] - retrofit_param["temp_i_h_targ"]) *
                                                   house_data["h"]["beta_h_d"][m] ** (1 / house_data["h"]["n"]) +
                                                   retrofit_param["temp_i_h_targ"]))
    temp_I = {}
    for m in months["days"].keys():
        temp_I[m] = {"heated": house_data["temp_ih"][m], "unheated": retrofit_param["temp_i_heated"]}

    for z in ["heated", "unheated"]:
        house_data["Q_h_d"][z] = {}
        for i in house_data["h"]["U"].keys():
            house_data["Q_h_d"][z][i] = {}
            for m in months["days"].keys():

                house_data["Q_h_d"][z][i][m] = 1/1000 * house_data["h"]["U"][i] * house_data["h"]["L"][i] *\
                                                (house_data["h"]["temp_hc_av"][m] - temp_I[m][z]) * house_data["h"]["t_h_op"][m]

    for m in months["days"].keys():
        if house_data["h"]["net_type"] != "I":
            if house_data["h"]["storage_zone"] == "unheated" or house_data["h"]["generator_zone"] == "unheated":
                house_data["Q_h_d_tot"][m] = sum(house_data["Q_h_d"]["heated"][i][m] for i in ["V", "C"]) +\
                                              house_data["Q_h_d"]["unheated"]["D"][m]
                house_data["Q_I_h_d"][m] = sum(house_data["Q_h_d"]["heated"][i][m] for i in ["V", "C"])
            else:
                house_data["Q_h_d_tot"][m] = sum(house_data["Q_h_d"]["heated"][i][m] for i in house_data["h"]["U"].keys())
                house_data["Q_I_h_d"][m] = house_data["Q_h_d_tot"][m]
        elif house_data["h"]["net_type"] == "I":
            house_data["Q_h_d_tot"][m] = sum(house_data["Q_h_d"]["heated"][i][m] for i in house_data["h"]["U"].keys())
            house_data["Q_I_h_d"][m] = house_data["Q_h_d_tot"][m]
    return HouseDataWithHDistribution(**house_data)

def Q_h_s_calc(hdata: HouseDataWithHDistribution, rparam: RetrofitParameters, mparam: MonthsData) -> HouseDataWithHStorage:
    house_data = hdata.model_dump()
    retrofit_param = rparam.model_dump()
    months = mparam.model_dump()

    house_data["Q_h_s"] = {}
    house_data["Q_I_h_s"] = {}

    if house_data["h"]["storage"] is False:
        for m in months["days"].keys():
            house_data["Q_h_s"][m] = 0.0
            house_data["Q_I_h_s"][m] = 0.0
        house_data["h"]["V_s"] = 0.0
        house_data["h"]["Q_P0_s_day"] = 0.0
    else:
        V_s = 9.5 * house_data["Phi_h_max"] / 1000  # Eq. 6.4.2: V_s = 9.5 · P_n, assumes heat pump as generator
        Q_P0_s_day = 0.4 + 0.14 * V_s ** 0.5       # Eq. 71
        house_data["h"]["V_s"] = V_s
        house_data["h"]["Q_P0_s_day"] = Q_P0_s_day

        for m, d in months["days"].items():
            
            if house_data["h"]["storage_zone"] == "unheated":
                temp_I_s = retrofit_param["temp_i_unheated"]
            else:
                temp_I_s = house_data["temp_ih"][m]
            
            d_op_mth = retrofit_param["d_op_a"] / 365 * d                                           # Eq. 32
            Q_h_s_m = retrofit_param["f_con"] * (house_data["h"]["temp_hc_av"][m] - temp_I_s) / 45 \
                      * d_op_mth * Q_P0_s_day                                                       # Eq. 69
            house_data["Q_h_s"][m] = Q_h_s_m
            house_data["Q_I_h_s"][m] = 0.0 if house_data["h"]["storage_zone"] == "unheated" else Q_h_s_m  # Eq. 70

    return HouseDataWithHStorage(**house_data)

def Q_I_h_calc(hdata:HouseDataWithHStorage,mparam:MonthsData) -> HouseDataWithHGains:
    house_data = hdata.model_dump()
    months = mparam.model_dump()

    house_data["Q_I_h"] = {}
    house_data["Q_I_h_gen"] = {}
    for m in months["days"].keys():
        house_data["Q_I_h_gen"][m] = 0 # we want the generation independent of the energy need
        house_data["Q_I_h"][m] = house_data["Q_I_h_d"][m] + house_data["Q_I_h_s"][m] + house_data["Q_I_h_gen"][m]
    return HouseDataWithHGains(**house_data)

def Q_h_b_iter(hdata: HouseDataWithHNeed ,rparam: RetrofitParameters,mparam: MonthsData) -> HouseDataWithHNeedIter:
    months = mparam.model_dump()

    i = 1
    e = 1
    hdata_iter = hdata.model_copy(deep=True)
    house_data = hdata.model_dump()
    while i <= 10 and e > 0.001:
        Q_h_b_old = house_data["Q_h_b"].copy()
        hdata_iter = HouseDataWithHNeed(**house_data)
        hdata_iter = Iter_H_DHW(hdata_iter, rparam, mparam)
        fields = set(HouseDataWithHNeed.model_fields)
        house_data = hdata_iter.model_dump(include=fields)
        Q_h_b_new = house_data["Q_h_b"].copy()
        #print(Q_h_b_new)

        if sum(Q_h_b_old[m] for m in months["days"].keys()) > 0:
            e = abs(sum(Q_h_b_old[m] for m in months["days"].keys())-
                    sum(Q_h_b_new[m] for m in months["days"].keys()))/sum(Q_h_b_old[m] for m in months["days"].keys())
        else:
            e = 0
            warnings.warn("No heat demand for house {} (also possible during retrofit calculation). Check data.".format(house_data["id"]))
        i += 1

    hdata_iter.i = i
    hdata_iter.e = e
    return hdata_iter

def Iter_H_DHW(hdata: HouseDataWithHNeed ,rparam: RetrofitParameters,mparam: MonthsData) -> HouseDataWithHNeedIter:
    hdata = t_h_calc(hdata, rparam, mparam)
    hdata = Q_w_b_calc(hdata, rparam, mparam)
    hdata = Q_w_d_calc(hdata, rparam, mparam)
    hdata = Q_w_s_calc(hdata, rparam, mparam)
    hdata = Q_I_w_calc(hdata, mparam)
    hdata = Q_h_ce_calc(hdata, mparam)
    hdata = Q_h_d_calc(hdata, rparam, mparam)
    hdata = Q_h_s_calc(hdata, rparam, mparam)
    hdata = Q_I_h_calc(hdata, mparam)


    house_data = hdata.model_dump()
    months = mparam.model_dump()
    retrofit_param = rparam.model_dump()

    for m in months["days"].keys():
        house_data["Q_I_source_h"][m] = house_data["Q_I_h"][m] + house_data["Q_I_w"][m]
        house_data["Q_source"][m] = house_data["Q_source0"][m] + house_data["Q_I_source_h"][m]

    house_data["eta"] = eta_calc(house_data, retrofit_param, months)
    for m in months["days"].keys():
        Q_h_b_m = house_data["Q_sink"][m] - house_data["eta"][m] * house_data["Q_source"][m]
        house_data["Q_h_b"][m] = Q_h_b_m if Q_h_b_m > 1.0 else 0.0

    house_data["Q_h_b_year"] = sum(house_data["Q_h_b"][m] for m in months["days"].keys())
    house_data["Q_h_b_year_per_sqm"] = house_data["Q_h_b_year"] / house_data["A_NFA"]
    #print(house_data["Q_h_b_year_per_sqm"])
    return HouseDataWithHNeedIter(**house_data)


def Q_outg_calc(hdata: HouseDataWithHNeedIter, mparam: MonthsData) -> HouseDataWithOutG:
    house_data = hdata.model_dump()
    months = mparam.model_dump()

    house_data["Q_h_outg"] = {}
    house_data["Q_w_outg"] = {}
    house_data["Q_outg"] = {}
    for m in months["days"].keys():
        house_data["Q_h_outg"][m] = house_data["Q_h_b"][m] + house_data["Q_h_ce"][m] + \
                                    house_data["Q_h_d_tot"][m] + house_data["Q_h_s"][m]
        house_data["Q_w_outg"][m] = house_data["Q_w_b"][m] + house_data["Q_w_ce"][m] + \
                                    house_data["Q_w_d_tot"][m] + house_data["Q_w_s"][m]
        house_data["Q_outg"][m] =  house_data["Q_h_outg"][m] + house_data["Q_w_outg"][m]
    house_data["Q_h_outg_year"] = sum(house_data["Q_h_outg"][m] for m in months["days"].keys())
    house_data["Q_h_outg_year_per_sqm"] = house_data["Q_h_outg_year"] / house_data["A_NFA"]

    house_data["Q_w_outg_year"] = sum(house_data["Q_w_outg"][m] for m in months["days"].keys())
    house_data["Q_w_outg_year_per_sqm"] = house_data["Q_w_outg_year"] / house_data["A_NFA"]

    house_data["Q_outg_year"] = house_data["Q_h_outg_year"] + house_data["Q_w_outg_year"]
    house_data["Q_outg_year_per_sqm"] = house_data["Q_outg_year"]/house_data["A_NFA"]
    return HouseDataWithOutG(**house_data)

def generated_energy_output_calc(hdata: InputHouseData, rparam: RetrofitParameters, mparam: MonthsData,
                                 sparam: Months,TB_FX: bool = False) -> HouseDataWithOutG:
    hdata = reference_values_calc(hdata)
    hdata = Q_el_b_calc(hdata, mparam)
    hdata = H_T_calc(hdata, TB_FX=TB_FX)
    hdata = H_V_calc(hdata, rparam, mparam)
    hdata = temp_calc(hdata, rparam, mparam)
    hdata = Q_S_calc(hdata, rparam, sparam, mparam)
    hdata = Q_h_b_calc(hdata, rparam, mparam)

    hdata = Q_h_b_iter(hdata, rparam, mparam)

    # Use data from Schoch
    # house_data = data.model_dump()
    # house_data["Q_h_b"] = {"Jan": 1762.0, "Feb": 1510.7, "Mar": 1168.4, "Apr": 408.2,
    #                         "May": 38.0, "Jun": 0.0, "Jul": 0.0, "Aug": 0.0,
    #                         "Sep": 98.1, "Oct": 709.0, "Nov": 1459.0, "Dec": 1861.9}
    # data = HouseDataWithHNeed(**house_data)

    # hdata = t_h_calc(hdata, rparam, mparam)
    # hdata = Q_w_b_calc(hdata, mparam)
    # hdata = Q_w_d_calc(hdata, rparam, mparam)
    # hdata = Q_w_s_calc(hdata, rparam, mparam)
    # hdata = Q_I_w_calc(hdata, mparam)
    # hdata = Q_h_ce_calc(hdata, mparam)
    # hdata = Q_h_d_calc(hdata, rparam, mparam)
    # hdata = Q_h_s_calc(hdata, mparam)
    # hdata = Q_I_h_calc(hdata, mparam)
    hdata = Q_outg_calc(hdata, mparam)
    return hdata



if __name__ == "__main__":

    hdata = get_test_house()
    rparam,mparam,sparam,_  = get_retrofit_param()
    TB_FX = False #False for DIN V 18599 2018, True for DIN V 18599 2011
    rdata = get_retrofit_data()
    rmdata = RetrofitMeasureSelection(**RETROFIT_MEASURES)

    hdata = use_retrofit_data(hdata, rdata, rmdata)
    hdata = generated_energy_output_calc(hdata, rparam, mparam, sparam, TB_FX)

    house_data = hdata.model_dump()
    months = mparam.model_dump()
    print(house_data["Q_h_b_year_per_sqm"])
    print(house_data["Q_outg_year_per_sqm"])
    print(house_data["Q_outg_year"])
    print("Test")
    # sum(house_data["Q_h_ce"][m] for m in months["days"].keys())/house_data["A_NFA"]


