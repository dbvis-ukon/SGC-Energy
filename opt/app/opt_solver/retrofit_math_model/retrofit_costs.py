import math
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import copy

pd.set_option("display.max_columns", None)

from app.data_models.retrofit_model import InputHouseData, HouseDataWithRefVal, HouseDataWithOutG, RetrofitData, \
    RetrofitMeasureSelection, RetrofitParameters, MonthsData, Months, RetrofitCostsParameters, RetrofitMeasureCostData, \
    RetrofitEffectiveCosts, RetrofitRawCostFunction, RetrofitCostsParametersABType, EnvelopeTransmission, \
    EnvelopeBase
from app.opt_solver.retrofit_math_model.retrofit_din_calc import use_retrofit_data, generated_energy_output_calc, reference_values_calc
from app.constants.retrofit_defaults import ENVELOPE_MEASURES
from app.config.base_paths import DEBUG_RETROFIT_PATH
from app.constants.units import VAT

def sync_true_values(d1:dict, d2:dict) -> dict:
    for key, value in d1.items():
        if key not in d2:
            continue
        if isinstance(value, dict) and isinstance(d2[key], dict):
            sync_true_values(value, d2[key])
        else:
            if value is True:
                d2[key] = True
    return d2


# Cost regression per m^2 at x (thickness in cm, window size or 1).
def _regression(p: RetrofitCostsParametersABType, x: float) -> float:
    if p.regr == "lin":
        return p.a * x + p.b
    if p.regr == "exp":
        return p.a * x ** p.b
    raise ValueError(f"Unknown regr type: {p.regr}")

def calculate_costs_retrofit(hdata: HouseDataWithRefVal, rdata: RetrofitData, cparam: RetrofitCostsParameters) -> RetrofitMeasureCostData:
    house_data = hdata.model_dump()
    retrofit_data = rdata.model_dump()
    costs_param = cparam.model_dump()

    rcosts_data = {"id": house_data["id"],"price_heat":costs_param["price_heat"] ,"envl": {}, "other": {}}

    fac_i = costs_param["i_con"] / costs_param["i_con_2015"] * costs_param["i_loc"] / VAT  # gross -> net
    fac_i_acc = (1+costs_param["acc"]) * fac_i


    house_size = "SFH" if house_data["iwu_size"] in ["SFH", "TH"] else "MFH"
    for e in house_data["envl"].keys():
        rcosts_data["envl"][e] = {}
        el = retrofit_data["envl"][e]
        catalog = getattr(ENVELOPE_MEASURES, e)

        if el["spec"]:
            p = catalog[el["spec"]].costs
            p = p[house_size] if isinstance(p, dict) else p
            # window costs depend on the average window size
            x = house_data["envl"][e]["A"]["av"] if e == "window" else 1
            costs_per_sqm_comp = _regression(p, x) * fac_i_acc
        else:
            costs_per_sqm_comp = sum(_regression(catalog[m["spec"]].costs, m["d"] * 100)
                                     for m in el["insulation"]) * fac_i_acc

        rcosts_data["envl"][e]["costs"] = costs_per_sqm_comp * house_data["envl"][e]["A"]["total"]
        rcosts_data["envl"][e]["costs_per_sqm"] = rcosts_data["envl"][e]["costs"]/house_data["A_living"]

    for k in costs_param["other"].keys():
        if costs_param["other"][k] is None:
            continue
        rcosts_data["other"][k] = {}
        a = costs_param["other"][k]["a"]
        b = costs_param["other"][k]["b"]
        regr = costs_param["other"][k]["regr"]
        i_ref_key = costs_param["other"][k].get("i_ref") or "i_con_2015"
        fac_i_k = costs_param["i_con"] / costs_param[i_ref_key] * costs_param["i_loc"] / VAT  # gross -> net

        if k in ["hydr"]:
            x = 1
        else:
            x = house_data["A_living"]

        if k in ["archi", "cons"]:
            fac = fac_i_k
        else:
            fac = (1 + costs_param["acc"]) * fac_i_k

        if regr == "lin":
            rcosts_data["other"][k]["costs_per_sqm"] = (a * x + b) * fac
        elif regr == "exp":
            rcosts_data["other"][k]["costs_per_sqm"] = (a * x ** b) * fac

        rcosts_data["other"][k]["costs"] = rcosts_data["other"][k]["costs_per_sqm"] * house_data["A_living"]

    return RetrofitMeasureCostData(**rcosts_data)


def calc_install_phi(Phi_h_max_W: float, A_living: float, p: dict) -> tuple[float, float]:
    """Load-based installation cost for DH or HP. p must have a, b, regr."""
    phi_kw = Phi_h_max_W / 1000.0
    if p["regr"] == "exp":
        costs = p["a"] * phi_kw ** p["b"]
    elif p["regr"] == "lin":
        costs = p["a"] * phi_kw + p["b"]
    else:
        raise ValueError(f"Unknown regr type: {p['regr']}")
    return costs, costs / A_living


def get_Q_outg_year(hdata: HouseDataWithRefVal, rdata: RetrofitData, rparam: RetrofitParameters, mparam: MonthsData,
                                 sparam: Months, rmdata: RetrofitMeasureSelection) -> HouseDataWithOutG:
    hdata_temp = use_retrofit_data(hdata, rdata, rmdata)
    hdata_temp = generated_energy_output_calc(hdata_temp, rparam, mparam,
                                              sparam)
    return hdata_temp

# Extract per-element transmission loss and shares from a calculated building.
def extract_transmission(hdata: HouseDataWithOutG) -> EnvelopeTransmission:
    H_T_FX = hdata.H_T_FX
    envl = {}
    for e in EnvelopeBase.model_fields:
        el = getattr(hdata.envl, e)
        if el.A.total <= 0:
            envl[e] = None
            continue
        H_T = getattr(hdata.H_T_FX_envl, e)
        envl[e] = {"U": el.U, "H_T": H_T, "share": H_T / H_T_FX if H_T_FX > 0 else 0}

    return EnvelopeTransmission(envl=envl, H_T_FX=H_T_FX, H_T_TB=hdata.H_T_TB, U_TB=hdata.U_TB,
                                share_TB=hdata.H_T_TB / H_T_FX if H_T_FX > 0 else 0)

def calculate_eff_costs(hdata: InputHouseData, rdata: RetrofitData, rparam: RetrofitParameters, mparam: MonthsData,
                                sparam: Months, cparam: RetrofitCostsParameters) -> RetrofitEffectiveCosts:
    hdata_ref = reference_values_calc(hdata)
    house_data = hdata_ref.model_dump()
    costs_param = cparam.model_dump()
    rcosts_data = calculate_costs_retrofit(hdata_ref, rdata, cparam).model_dump()

    rmdata_old_dict = rdata.pre_applied.model_dump()
    rmdata_new_dict = rdata.to_apply.model_dump()
    rmdata = {"old": rmdata_old_dict,
              "new": sync_true_values(copy.deepcopy(rmdata_old_dict), rmdata_new_dict)}

    # measures that don't add to the "new" investment cost: already pre_applied (done before this
    # scenario) or not selected in to_apply. Envelope keys plus "heating" as the h_peri/hydr proxy.
    measures_ignored = [k for k, v in rmdata["old"]["envl"].items() if v]
    measures_ignored.extend([k for k, v in rmdata["new"]["envl"].items() if not v])
    if rmdata["old"]["other"]["h_peri"] and rmdata["old"]["other"]["hydr"]:
        measures_ignored.append("heating")
    if not rmdata["new"]["other"]["h_peri"] or not rmdata["new"]["other"]["hydr"]:
        measures_ignored.append("heating")

    price_heat = rcosts_data["price_heat"]
    reffc_data = {"id": house_data["id"],
                  "name": house_data["name"],
                  "price_heat": price_heat,
                  "price_el": costs_param["price_el"],
                  "cop": costs_param["cop"],
                  "A_NFA": house_data["A_NFA"],
                  "envl": {},
                  "other": {},
                  "transmission": {}}


    for s in ["old", "new"]:
        b = False if s == "old" else True
        rm_data_temp = rmdata[s]
        rmdata_temp = RetrofitMeasureSelection(**rm_data_temp)
        result_temp = get_Q_outg_year(hdata, rdata, rparam, mparam, sparam, rmdata_temp)
        reffc_data["transmission"][s] = extract_transmission(result_temp)
        Q_outg_year_temp = result_temp.Q_outg_year
        Q_outg_year_per_sqm_temp = result_temp.Q_outg_year_per_sqm
        Phi_h_max_temp = result_temp.Phi_h_max
        hp_phi_costs_temp, hp_phi_costs_per_sqm_temp = calc_install_phi(Phi_h_max_temp, house_data["A_living"], costs_param["hp_install_phi"])
        dh_phi_costs_temp, dh_phi_costs_per_sqm_temp = calc_install_phi(Phi_h_max_temp, house_data["A_living"], costs_param["dh_install_phi"])
        if s == "old":
            reffc_data["Q_el_b_year"] = result_temp.Q_el_b_year
            reffc_data["Q_el_b_year_per_sqm"] = result_temp.Q_el_b_year_per_sqm

        # selected measures only, without fix costs (as in the merit-order loop)
        heating_selected = "heating" not in measures_ignored
        costs_per_sqm = (sum(rcosts_data["envl"][e]["costs_per_sqm"] for e in rcosts_data["envl"].keys() if e not in measures_ignored) +
                         sum(rcosts_data["other"][o]["costs_per_sqm"] for o in ("h_peri", "hydr") if heating_selected)) if b else 0
        costs_total = (sum(rcosts_data["envl"][e]["costs"] for e in rcosts_data["envl"].keys() if e not in measures_ignored) +
                       sum(rcosts_data["other"][o]["costs"] for o in ("h_peri", "hydr") if heating_selected)) if b else 0

        reffc_data[s] = {"Q_outg_year": Q_outg_year_temp,
                        "Q_outg_year_per_sqm": Q_outg_year_per_sqm_temp,
                        "Phi_h_max": Phi_h_max_temp,
                        "savings_Phi_h_max": reffc_data["old"]["Phi_h_max"] - Phi_h_max_temp if b else 0,
                        "savings_energy_year": reffc_data["old"]["Q_outg_year"] - Q_outg_year_temp if b else 0,
                        "savings_energy_year_per_sqm": reffc_data["old"][
                                                         "Q_outg_year_per_sqm"] - Q_outg_year_per_sqm_temp if b else 0,
                        "costs_per_sqm": costs_per_sqm,
                        "costs_total": costs_total,
                        "eff_savings_per_euro": ((reffc_data["old"]["Q_outg_year"] - Q_outg_year_temp) / costs_total
                                                  if costs_total > 0 else 0) if b else math.inf,
                        "hp_install_phi_costs": hp_phi_costs_temp,
                        "hp_install_phi_costs_per_sqm": hp_phi_costs_per_sqm_temp,
                        "savings_hp_install_phi_costs": reffc_data["old"]["hp_install_phi_costs"] - hp_phi_costs_temp if b else 0,
                        "dh_install_phi_costs": dh_phi_costs_temp,
                        "dh_install_phi_costs_per_sqm": dh_phi_costs_per_sqm_temp,
                        "savings_dh_install_phi_costs": reffc_data["old"]["dh_install_phi_costs"] - dh_phi_costs_temp if b else 0,
                        }

    rm_data_m = copy.deepcopy(rmdata["old"])

    # fix costs
    reffc_data["fix"] = copy.deepcopy(reffc_data["old"])
    reffc_data["fix"]["costs_per_sqm"] = (rcosts_data["other"]["cons"]["costs_per_sqm"]
                                    + rcosts_data["other"]["archi"]["costs_per_sqm"]
                                    + rcosts_data["other"]["scaff"]["costs_per_sqm"])
    reffc_data["fix"]["costs_total"] = reffc_data["fix"]["costs_per_sqm"] * house_data["A_living"]
    reffc_data["fix"]["eff_savings_per_euro"] = math.inf
    reffc_data["fix_costs"] = {k: rcosts_data["other"][k]["costs"] for k in ("archi", "cons", "scaff")}
    reffc_data["fix_costs"]["total"] = reffc_data["fix"]["costs_total"]

    measures = [e for e in rcosts_data["envl"] if house_data["envl"][e]["A"]["total"] > 0]
    measures.append("heating")

    Q_outg_year_orig = reffc_data["old"]["Q_outg_year"]
    Q_outg_year_per_sqm_orig = reffc_data["old"]["Q_outg_year_per_sqm"]
    Phi_h_max_orig = reffc_data["old"]["Phi_h_max"]
    hp_phi_costs_orig = reffc_data["old"]["hp_install_phi_costs"]
    dh_phi_costs_orig = reffc_data["old"]["dh_install_phi_costs"]
    k = 0
    while measures:
        measures_eff = {"eff":{},"Q_outg_year":{}, "Q_outg_year_per_sqm":{}, "Phi_h_max": {}, "savings_Phi_h_max": {}, "costs_per_sqm": {}, "costs_total": {}, "hp_install_phi_costs": {}, "hp_install_phi_costs_per_sqm": {}, "savings_hp_install_phi_costs": {}, "dh_install_phi_costs": {}, "dh_install_phi_costs_per_sqm": {}, "savings_dh_install_phi_costs": {}}
        for m in measures:
            flag_env = False
            if m in rcosts_data["envl"].keys():
                flag_env = True
                rm_data_m["envl"][m] = True if m not in measures_ignored else rmdata["old"]["envl"][m]
                costs_per_sqm_m = rcosts_data["envl"][m]["costs_per_sqm"]
                costs_total_m = rcosts_data["envl"][m]["costs"]
                # added to fix costs
                # if m == "ext_wall" or m == "roof" and ("ext_wall" in measures and "roof" in measures):
                #     costs_per_sqm_m += rcosts_data["other"]["archi"]["costs_per_sqm"] + rcosts_data["other"]["scaff"]["costs_per_sqm"]
            else:
                rm_data_m["other"]["hydr"] = True if "heating" not in measures_ignored else rmdata["old"]["other"]["hydr"]
                rm_data_m["other"]["h_peri"] = True if "heating" not in measures_ignored else rmdata["old"]["other"]["h_peri"]
                costs_per_sqm_m = rcosts_data["other"]["h_peri"]["costs_per_sqm"] + rcosts_data["other"]["hydr"]["costs_per_sqm"]
                costs_total_m = rcosts_data["other"]["h_peri"]["costs"] + rcosts_data["other"]["hydr"]["costs"]

            if m in measures_ignored:
                costs_per_sqm_m = 0
                costs_total_m = 0

            rmdata_m = RetrofitMeasureSelection(**rm_data_m)
            result_m = get_Q_outg_year(hdata, rdata, rparam, mparam, sparam, rmdata_m)
            Q_outg_year_m = result_m.Q_outg_year
            Q_outg_year_per_sqm_m = result_m.Q_outg_year_per_sqm
            Phi_h_max_m = result_m.Phi_h_max
            hp_phi_costs_m, hp_phi_costs_per_sqm_m = calc_install_phi(Phi_h_max_m, house_data["A_living"], costs_param["hp_install_phi"])
            dh_phi_costs_m, dh_phi_costs_per_sqm_m = calc_install_phi(Phi_h_max_m, house_data["A_living"], costs_param["dh_install_phi"])
            # fix costs in separate part
            # if k == 0:
            #     costs_per_sqm_m += (rcosts_data["other"]["cons"]["costs_per_sqm"]
            #                         + rcosts_data["other"]["archi"]["costs_per_sqm"]
            #                         + rcosts_data["other"]["scaff"]["costs_per_sqm"])

            measures_eff["Q_outg_year"][m] = Q_outg_year_m
            measures_eff["Q_outg_year_per_sqm"][m] = Q_outg_year_per_sqm_m
            measures_eff["Phi_h_max"][m] = Phi_h_max_m
            measures_eff["savings_Phi_h_max"][m] = Phi_h_max_orig - Phi_h_max_m
            measures_eff["eff"][m] = (Q_outg_year_orig - Q_outg_year_m) / costs_total_m if costs_total_m > 0 else 0
            measures_eff["costs_per_sqm"][m] = costs_per_sqm_m
            measures_eff["costs_total"][m] = costs_total_m
            measures_eff["hp_install_phi_costs"][m] = hp_phi_costs_m
            measures_eff["hp_install_phi_costs_per_sqm"][m] = hp_phi_costs_per_sqm_m
            measures_eff["savings_hp_install_phi_costs"][m] = hp_phi_costs_orig - hp_phi_costs_m
            measures_eff["dh_install_phi_costs"][m] = dh_phi_costs_m
            measures_eff["dh_install_phi_costs_per_sqm"][m] = dh_phi_costs_per_sqm_m
            measures_eff["savings_dh_install_phi_costs"][m] = dh_phi_costs_orig - dh_phi_costs_m

            if flag_env:
                rm_data_m["envl"][m] = rmdata["old"]["envl"][m]
            else:
                rm_data_m["other"]["hydr"] = rmdata["old"]["other"]["hydr"]
                rm_data_m["other"]["h_peri"] = rmdata["old"]["other"]["h_peri"]

        m_eff = max(measures_eff["eff"], key=measures_eff["eff"].get)
        # print(measures)
        # print(measures_eff["eff"])
        d_m_eff =  {"Q_outg_year": measures_eff["Q_outg_year"][m_eff],
                        "Q_outg_year_per_sqm": measures_eff["Q_outg_year_per_sqm"][m_eff],
                        "Phi_h_max": measures_eff["Phi_h_max"][m_eff],
                        "savings_Phi_h_max": measures_eff["savings_Phi_h_max"][m_eff],
                        "savings_energy_year": Q_outg_year_orig - measures_eff["Q_outg_year"][m_eff],
                        "savings_energy_year_per_sqm": Q_outg_year_per_sqm_orig - measures_eff["Q_outg_year_per_sqm"][m_eff],
                        #"savings_energy_measure_per_cent": (Q_outg_year_per_sqm_orig - measures_eff["Q_outg_year_per_sqm"][m_eff])/reffc_data["new"]["savings_year_per_sqm"] if reffc_data["new"]["savings_year_per_sqm"] > 0 else 0,
                        "costs_per_sqm" : measures_eff["costs_per_sqm"][m_eff],
                        "costs_total": measures_eff["costs_total"][m_eff],
                        "eff_savings_per_euro": measures_eff["eff"][m_eff],
                        "hp_install_phi_costs": measures_eff["hp_install_phi_costs"][m_eff],
                        "hp_install_phi_costs_per_sqm": measures_eff["hp_install_phi_costs_per_sqm"][m_eff],
                        "savings_hp_install_phi_costs": measures_eff["savings_hp_install_phi_costs"][m_eff],
                        "dh_install_phi_costs": measures_eff["dh_install_phi_costs"][m_eff],
                        "dh_install_phi_costs_per_sqm": measures_eff["dh_install_phi_costs_per_sqm"][m_eff],
                        "savings_dh_install_phi_costs": measures_eff["savings_dh_install_phi_costs"][m_eff]}

        if m_eff in rcosts_data["envl"].keys():
            reffc_data["envl"][m_eff] = d_m_eff
            rm_data_m["envl"][m_eff] = True if m_eff not in measures_ignored else rmdata["old"]["envl"][m_eff]
        else:
            reffc_data["other"]["h_peri"] = d_m_eff
            reffc_data["other"]["hydr"] = d_m_eff
            rm_data_m["other"]["h_peri"] = True if "heating" not in measures_ignored else rmdata["old"]["other"]["hydr"]
            rm_data_m["other"]["hydr"] = True if "heating" not in measures_ignored else rmdata["old"]["other"]["h_peri"]

        measures.remove(m_eff)
        Q_outg_year_orig = measures_eff["Q_outg_year"][m_eff]
        Q_outg_year_per_sqm_orig = measures_eff["Q_outg_year_per_sqm"][m_eff]
        Phi_h_max_orig = measures_eff["Phi_h_max"][m_eff]
        hp_phi_costs_orig = measures_eff["hp_install_phi_costs"][m_eff]
        dh_phi_costs_orig = measures_eff["dh_install_phi_costs"][m_eff]
        k += 1

    for e in rcosts_data["envl"]:
        reffc_data["envl"].setdefault(e, None)
    return RetrofitEffectiveCosts(**reffc_data)

# Divide costs by savings; 0/0 -> 0, x/0 -> None (never amortizes).
def _amortization(costs: pd.Series, savings: pd.Series) -> pd.Series:
    ratio = (costs / savings).fillna(0)
    return ratio.astype(object).where(~ratio.isin([math.inf, -math.inf]), None)

def build_raw_cost_func(rfcdata:RetrofitEffectiveCosts, print_fig:bool = False,
                        path:Path = DEBUG_RETROFIT_PATH) -> RetrofitRawCostFunction:
    reffc_data = rfcdata.model_dump()

    envl_active = {e: v for e, v in reffc_data["envl"].items() if v is not None}
    df_cost_func = pd.DataFrame.from_dict(envl_active, orient="index")
    df_cost_func.loc["heating"] = reffc_data["other"]["h_peri"]
    df_cost_func.loc["old"] = reffc_data["old"]
    df_cost_func.loc["new"] = reffc_data["new"]
    df_cost_func.loc["fix"] = reffc_data["fix"]

    # calculate more values
    df_cost_func["savings_energy_measure_per_cent"] = ((reffc_data["old"]["Q_outg_year_per_sqm"] -
                                                       df_cost_func["Q_outg_year_per_sqm"])/reffc_data["new"]["savings_energy_year_per_sqm"]
                                                       if reffc_data["new"]["savings_energy_year_per_sqm"] > 0 else 0)
    df_cost_func["savings_total_energy_per_cent"] = (df_cost_func["savings_energy_year_per_sqm"]/
                                                                reffc_data["old"]["Q_outg_year_per_sqm"]
                                                                if reffc_data["old"]["Q_outg_year_per_sqm"] > 0 else 0)
    df_cost_func["savings_total_energy_cumulative_per_cent"] = ((reffc_data["old"]["Q_outg_year_per_sqm"] -
                                                        df_cost_func["Q_outg_year_per_sqm"]) / reffc_data["old"][
                                                           "Q_outg_year_per_sqm"]
                                                       if reffc_data["old"]["Q_outg_year_per_sqm"] > 0 else 0)
    price_heat_hp = reffc_data["price_el"] / reffc_data["cop"]

    df_cost_func["energy_costs_year_dh"] = df_cost_func["Q_outg_year"] * reffc_data["price_heat"]
    df_cost_func["energy_costs_year_hp"] = df_cost_func["Q_outg_year"] * price_heat_hp
    df_cost_func["savings_energy_costs_year_dh"] = df_cost_func["savings_energy_year"] * reffc_data["price_heat"]
    df_cost_func["savings_energy_costs_year_hp"] = df_cost_func["savings_energy_year"] * price_heat_hp
    df_cost_func["amortization_dh"] = _amortization(df_cost_func["costs_total"], df_cost_func["savings_energy_costs_year_dh"])
    df_cost_func["amortization_hp"] = _amortization(df_cost_func["costs_total"], df_cost_func["savings_energy_costs_year_hp"])

    # save and delete new before cumulative costs
    costs_new = df_cost_func.loc["new"].to_dict()
    df_cost_func = df_cost_func.drop(index="new")

    # sort costs and calculate cumulative costs
    df_cost_func = df_cost_func.sort_values(by="eff_savings_per_euro", ascending=False)

    for c in ["costs_per_sqm", "costs_total"]:
        df_cost_func[c+"_cumulative_with_fix"] = df_cost_func[c].cumsum()
        df_cost_func[c + "_cumulative_no_fix"] = df_cost_func[c].where(df_cost_func.index != "fix", 0).cumsum()

    df_cost_func["savings_energy_costs_cumulative_year_dh"] = df_cost_func["savings_energy_costs_year_dh"].cumsum()
    df_cost_func["savings_energy_costs_cumulative_year_hp"] = df_cost_func["savings_energy_costs_year_hp"].cumsum()
    for c in ["cumulative_with_fix", "cumulative_no_fix"]:
        df_cost_func["amortization_" + c + "_dh"] = _amortization(df_cost_func["costs_total_" + c], df_cost_func["savings_energy_costs_cumulative_year_dh"])
        df_cost_func["amortization_" + c + "_hp"] = _amortization(df_cost_func["costs_total_" + c], df_cost_func["savings_energy_costs_cumulative_year_hp"])


    # build dict for type
    raw = df_cost_func.to_dict(orient="index")
    for e in reffc_data["envl"]:
        raw.setdefault(e, None)
    rrawcf_data = {"id": reffc_data["id"], "name": reffc_data["name"],
                   "Q_el_b_year": reffc_data["Q_el_b_year"],
                   "Q_el_b_year_per_sqm": reffc_data["Q_el_b_year_per_sqm"],
                   "A_NFA": reffc_data["A_NFA"],
                   "raw": raw,
                   "new": costs_new,
                   "fix_costs": reffc_data["fix_costs"],
                   "transmission": reffc_data["transmission"]}

    if print_fig:
        path.mkdir(parents=True, exist_ok=True)
        has_cost_change = (df_cost_func["costs_total"] > 0) & (df_cost_func.index != "fix")
        has_energy_change = df_cost_func["savings_energy_year"] > 0
        df_plot = df_cost_func[has_cost_change | has_energy_change | (df_cost_func.index == "old")]
        x_values = df_plot["costs_total_cumulative_no_fix"]
        x_values_keur = x_values / 1000.0
        y_conspt = df_plot["Q_outg_year"] / 1000.0  # kWh → MWh
        y_load = df_plot["Phi_h_max"] / 1000.0  # W → kW
        x_load = df_plot["Phi_h_max"] / 1000.0  # W → kW
        y_hp_costs = df_plot["hp_install_phi_costs"]
        y_dh_costs = df_plot["dh_install_phi_costs"]
        _label_map = {"ext_wall": "ext. wall", "old": "initial"}
        xy_text = [_label_map.get(t, t) for t in df_plot.index]

        _id = reffc_data["id"]
        _name = reffc_data["name"] or ""
        _safe_name = _name.replace(".", "_").replace(" ", "_") if _name else ""
        _prefix = f"{_id}_{_safe_name}_" if _safe_name else f"{_id}_"

        fig1, ax1 = plt.subplots(figsize=(6, 5))
        ax1.plot(x_values_keur, y_conspt, marker="o", linewidth=2, markersize=9)
        ax1.set_xlabel("Cumulative retrofit costs in thousand €", fontsize=14)
        ax1.set_ylabel("Annual heat demand in MWh/a", fontsize=14)
        ax1.tick_params(labelsize=14)
        ax1.grid(True, alpha=0.3)
        ax1.margins(x=0.1, y=0.08)
        for i, (x, y, t) in enumerate(zip(x_values_keur, y_conspt, xy_text)):
            if i % 2 == 0:
                ax1.annotate(t, xy=(x, y), xytext=(3, 3), textcoords="offset points", fontsize=12, ha="left", va="bottom")
            else:
                ax1.annotate(t, xy=(x, y), xytext=(-3, -3), textcoords="offset points", fontsize=12, ha="right", va="top")
        fig1.tight_layout()
        fig1.savefig(path / Path(_prefix + "annual_heat_demand.pdf"))
        plt.close(fig1)

        fig2, ax2 = plt.subplots(figsize=(6, 5))
        ax2.plot(x_values_keur, y_load, marker="o", color="tab:orange", linewidth=2, markersize=9)
        ax2.set_xlabel("Cumulative retrofit costs in thousand €", fontsize=14)
        ax2.set_ylabel("Peak heating load in kW", fontsize=14)
        ax2.tick_params(labelsize=14)
        ax2.grid(True, alpha=0.3)
        ax2.margins(x=0.1, y=0.08)
        for i, (x, y, t) in enumerate(zip(x_values_keur, y_load, xy_text)):
            if i % 2 == 0:
                ax2.annotate(t, xy=(x, y), xytext=(3, 3), textcoords="offset points", fontsize=12, ha="left", va="bottom")
            else:
                ax2.annotate(t, xy=(x, y), xytext=(-3, -3), textcoords="offset points", fontsize=12, ha="right", va="top")
        fig2.tight_layout()
        fig2.savefig(path / Path(_prefix + "peak_heating_load.pdf"))
        plt.close(fig2)

        y_hp_costs_keur = y_hp_costs / 1000.0
        fig3, ax3 = plt.subplots(figsize=(6, 5))
        ax3.plot(x_values_keur, y_hp_costs_keur, marker="o", color="tab:green", linewidth=2, markersize=9)
        ax3.set_xlabel("Cumulative retrofit costs in thousand €", fontsize=14)
        ax3.set_ylabel("HP installation costs in thousand €", fontsize=14)
        ax3.tick_params(labelsize=14)
        ax3.grid(True, alpha=0.3)
        ax3.margins(x=0.1, y=0.08)
        for i, (x, y, t) in enumerate(zip(x_values_keur, y_hp_costs_keur, xy_text)):
            if i % 2 == 0:
                ax3.annotate(t, xy=(x, y), xytext=(3, 3), textcoords="offset points", fontsize=12, ha="left", va="bottom")
            else:
                ax3.annotate(t, xy=(x, y), xytext=(-3, -3), textcoords="offset points", fontsize=12, ha="right", va="top")
        fig3.tight_layout()
        fig3.savefig(path / Path(_prefix + "hp_installation.pdf"))
        plt.close(fig3)

        y_dh_costs_keur = y_dh_costs / 1000.0
        fig4, ax4 = plt.subplots(figsize=(6, 5))
        ax4.plot(x_values_keur, y_dh_costs_keur, marker="o", color="tab:cyan", linewidth=2, markersize=9)
        ax4.set_xlabel("Cumulative retrofit costs in thousand €", fontsize=14)
        ax4.set_ylabel("DH installation costs in thousand €", fontsize=14)
        ax4.tick_params(labelsize=14)
        ax4.grid(True, alpha=0.3)
        ax4.margins(x=0.1, y=0.08)
        for i, (x, y, t) in enumerate(zip(x_values_keur, y_dh_costs_keur, xy_text)):
            if i % 2 == 0:
                ax4.annotate(t, xy=(x, y), xytext=(3, 3), textcoords="offset points", fontsize=12, ha="left", va="bottom")
            else:
                ax4.annotate(t, xy=(x, y), xytext=(-3, -3), textcoords="offset points", fontsize=12, ha="right", va="top")
        fig4.tight_layout()
        fig4.savefig(path / Path(_prefix + "dh_installation.pdf"))
        plt.close(fig4)

    return RetrofitRawCostFunction(**rrawcf_data)
