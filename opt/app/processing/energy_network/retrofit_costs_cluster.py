import numpy as np

from app.data_models.back_end_model_data import NodeId_int, CleanPlotData
from app.data_models.retrofit_model import RetrofitRawCostFunction, RetrofitCostFunctionBaseType, RetrofitRawCostFunctionElements
from app.data_models.processing_types import ClusterType, MergedBuildingData, ClusterRetrofitCostFunctionMap, MeritOrderStep
from app.constants.network_defaults import SIMULTANEITY_FACTOR, FULL_LOAD_HOURS_HEAT
from app.constants.units import EUR_TO_MEUR, KWH_TO_GWH, GWH_TO_MWH


def build_cluster_cost_function(
    building_costs: list[RetrofitRawCostFunction],
) -> tuple[list[float], list[float], list[float], list[float], list[float]]:
    """
    Builds piecewise linear cost curves for a cluster via global merit order.

    Applies renovation measures across all buildings in the cluster in descending
    efficiency order (energy saved per €). Fixed costs (cons, archi, scaff) are
    excluded — they are handled separately in the optimization model.

    Returns:
        x: cumulative renovation costs in M€ (starts at 0)
        y_conspt: remaining cluster heat consumption in GWh/a (starts at unrenovated total)
        y_load: remaining cluster peak heating load in MW (starts at unrenovated total)
        y_hp_cost: remaining load-based HP installation cost in M€ (starts at unrenovated total)
        y_dh_cost: remaining load-based DH installation cost in M€ (starts at unrenovated total)
    """
    variable_measure_keys = [k for k in RetrofitRawCostFunctionElements.model_fields if k not in {"old", "fix"}]

    y_conspt_0 = sum(rc.raw.old.Q_outg_year for rc in building_costs)
    # y_load_0 = sum(rc.raw.old.Phi_h_max for rc in building_costs) * W_TO_MW * SIMULTANEITY_FACTOR  # Step 9b: Phi_h_max
    y_load_0 = y_conspt_0 * KWH_TO_GWH * GWH_TO_MWH / FULL_LOAD_HOURS_HEAT * SIMULTANEITY_FACTOR  # Step 9a: full-load hours
    y_hp_cost_0 = sum(rc.raw.old.hp_install_phi_costs for rc in building_costs)
    y_dh_cost_0 = sum(rc.raw.old.dh_install_phi_costs for rc in building_costs)

    steps: list[tuple[float, float, float, float, float, float]] = []
    for rc in building_costs:
        for key in variable_measure_keys:
            measure = getattr(rc.raw, key)
            if not isinstance(measure, RetrofitCostFunctionBaseType):
                continue
            if measure.costs_total <= 0 or measure.savings_energy_year <= 0:
                continue
            steps.append((
                measure.eff_savings_per_euro,
                measure.costs_total,
                measure.savings_energy_year,
                measure.savings_Phi_h_max,
                measure.savings_hp_install_phi_costs,
                measure.savings_dh_install_phi_costs,
            ))

    steps.sort(key=lambda s: s[0], reverse=True)

    x: list[float] = [0.0]
    y_conspt: list[float] = [y_conspt_0]
    y_load: list[float] = [y_load_0]
    y_hp_cost: list[float] = [y_hp_cost_0]
    y_dh_cost: list[float] = [y_dh_cost_0]
    cum_cost = 0.0
    cum_conspt = y_conspt_0
    cum_load = y_load_0
    cum_hp_cost = y_hp_cost_0
    cum_dh_cost = y_dh_cost_0

    for _eff, delta_cost, delta_conspt, _, delta_hp_phi_cost, delta_dh_phi_cost in steps:
        cum_cost += delta_cost
        cum_conspt = max(cum_conspt - delta_conspt, 0.0)
        # cum_load = max(cum_load - delta_load_W * W_TO_MW * SIMULTANEITY_FACTOR, 0.0)  # Step 9b: Phi_h_max
        cum_load = cum_conspt * KWH_TO_GWH * GWH_TO_MWH / FULL_LOAD_HOURS_HEAT * SIMULTANEITY_FACTOR  # Step 9a: full-load hours
        cum_hp_cost = max(cum_hp_cost - delta_hp_phi_cost, 0.0)
        cum_dh_cost = max(cum_dh_cost - delta_dh_phi_cost, 0.0)
        x.append(cum_cost)
        y_conspt.append(cum_conspt)
        y_load.append(cum_load)
        y_hp_cost.append(cum_hp_cost)
        y_dh_cost.append(cum_dh_cost)

    x_meur = [xi * EUR_TO_MEUR for xi in x]  # already net (retrofit_costs.py applies VAT)
    return (
        x_meur,
        [yi * KWH_TO_GWH for yi in y_conspt],
        y_load,                                    # already in MW
        [yi * EUR_TO_MEUR for yi in y_hp_cost],    # already net prices
        [yi * EUR_TO_MEUR for yi in y_dh_cost],    # already net prices
    )


def fit_linear(x: list[float], y: list[float]) -> tuple[float, float]:
    m, a = np.polyfit(x, y, deg=1)
    return float(m), float(a)


def fit_quadratic(x: list[float], y: list[float]) -> tuple[float, float, float]:
    a2, a1, a0 = np.polyfit(x, y, deg=2)
    return float(a2), float(a1), float(a0)


def fit_exponential(x: list[float], y: list[float]) -> tuple[float, float]:
    # Filter points where y=0 — log(0) is undefined
    pairs = [(xi, yi) for xi, yi in zip(x, y) if yi > 0]
    x_pos = np.array([p[0] for p in pairs])
    y_pos = np.array([p[1] for p in pairs])

    # Normalize to [0, 1] using data range to avoid precision loss with large values (x ~ 1e6)
    x_scale = x_pos[-1] if x_pos[-1] > 0 else 1.0
    y_scale = y_pos[0] if y_pos[0] > 0 else 1.0
    b_neg_norm, log_a_norm = np.polyfit(x_pos / x_scale, np.log(y_pos / y_scale), deg=1)

    # Convert back to original units: a*exp(-b*x) = (a'*y_scale) * exp(-(b'/x_scale)*x)
    return float(np.exp(log_a_norm)) * y_scale, float(-b_neg_norm) / x_scale


def fit_piecewise_linear(x: list[float], y: list[float]) -> tuple[float, float, float, float]:
    x_arr = np.array(x)
    y_arr = np.array(y)

    best_sse = np.inf
    best_params: tuple[float, float, float, float] = (float(x_arr[0]), 0.0, float(y_arr[0]), 0.0)

    for i in range(1, len(x_arr) - 1):
        x_break = x_arr[i]
        x_left, y_left = x_arr[:i + 1], y_arr[:i + 1]
        x_right, y_right = x_arr[i:], y_arr[i:]

        m1, b = np.polyfit(x_left, y_left, deg=1)
        y_break = m1 * x_break + b

        # Slope-only OLS on right segment with fixed start point (continuity)
        dx = x_right - x_break
        dy = y_right - y_break
        dx2 = np.dot(dx, dx)
        m2 = float(np.dot(dx, dy) / dx2) if dx2 > 0 else 0.0

        y_pred_left = m1 * x_left + b
        y_pred_right = y_break + m2 * (x_right - x_break)
        sse = float(np.sum((y_left - y_pred_left) ** 2) + np.sum((y_right - y_pred_right) ** 2))

        if sse < best_sse:
            best_sse = sse
            best_params = (float(x_break), float(m1), float(b), m2)

    return best_params


def build_all_cluster_retrofit_cost_functions(
    clusters: ClusterType,
    plots: list[CleanPlotData],
    merged_by_plot_id: dict[int, list[MergedBuildingData]],
    retrofit_costs: list[RetrofitRawCostFunction],
) -> ClusterRetrofitCostFunctionMap:
    retrofit_costs_by_id = {rc.id: rc for rc in retrofit_costs}

    result: ClusterRetrofitCostFunctionMap = {}
    for cluster_id, cluster in clusters.items():
        if not cluster["plot_ids"]:
            continue

        building_costs: list[RetrofitRawCostFunction] = []
        for plot_idx in cluster["plot_ids"]:
            plot_id = plots[plot_idx]["id"]
            for mb in merged_by_plot_id.get(plot_id, []):
                if mb["id"] in retrofit_costs_by_id:
                    building_costs.append(retrofit_costs_by_id[mb["id"]])

        if building_costs:
            x, y_conspt, y_load, y_hp_cost, y_dh_cost = build_cluster_cost_function(building_costs)

            variable_measure_keys = [k for k in RetrofitRawCostFunctionElements.model_fields if k not in {"old", "fix"}]
            merit_steps: list[MeritOrderStep] = []
            for rc in building_costs:
                for key in variable_measure_keys:
                    measure = getattr(rc.raw, key)
                    if not isinstance(measure, RetrofitCostFunctionBaseType):
                        continue
                    if measure.costs_total <= 0 or measure.savings_energy_year <= 0:
                        continue
                    merit_steps.append(MeritOrderStep(
                        building_id=rc.id,
                        measure_key=key,
                        eff_savings_per_euro=measure.eff_savings_per_euro,
                        costs_total=measure.costs_total,
                        savings_energy_year=measure.savings_energy_year,
                        savings_Phi_h_max=measure.savings_Phi_h_max,
                        savings_hp_install_phi_costs=measure.savings_hp_install_phi_costs,
                        savings_dh_install_phi_costs=measure.savings_dh_install_phi_costs,
                    ))
            merit_steps.sort(key=lambda s: s["eff_savings_per_euro"], reverse=True)

            fix_cost_total = sum(
                rc.raw.fix.costs_total for rc in building_costs
                if isinstance(rc.raw.fix, RetrofitCostFunctionBaseType) and rc.raw.fix.costs_total > 0
            ) * EUR_TO_MEUR  # already net (retrofit_costs.py applies VAT)
            result[cluster_id] = {
                "raw_conspt": (x, y_conspt),
                "raw_load": (x, y_load),
                "linear_conspt": fit_linear(x, y_conspt),
                "linear_load": fit_linear(x, y_load),
                "quadratic_conspt": fit_quadratic(x, y_conspt),
                "exponential_conspt": fit_exponential(x, y_conspt),
                "piecewise_linear_conspt": fit_piecewise_linear(x, y_conspt),
                "piecewise_linear_load": fit_piecewise_linear(x, y_load),
                "fix_cost_total": fix_cost_total,
                "hp_fix_cost_total": y_hp_cost[0],   # load-based HP cost at zero retrofit (M€)
                "raw_hp_cost": (x, y_hp_cost),
                "linear_hp_cost": fit_linear(x, y_hp_cost),
                "piecewise_linear_hp_cost": fit_piecewise_linear(x, y_hp_cost),
                "dh_fix_cost_total": y_dh_cost[0],   # load-based DH cost at zero retrofit (M€)
                "raw_dh_cost": (x, y_dh_cost),
                "linear_dh_cost": fit_linear(x, y_dh_cost),
                "n_buildings": len(building_costs),
                "merit_order_steps": merit_steps,
            }

    return result
