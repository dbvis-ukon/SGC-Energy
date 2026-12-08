#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pyomo.environ as pyo

from app.data_models.input_grid_model import InputGridNetwork, NetworkParams, InputUserNetwork
from app.data_models.output_models import OutputNetwork, SolverInfeasibleError
from app.opt_solver.network_math_model.networkmodel import (
    build_model, solve_model, store_model, build_annuity_factors, select_dn_from_flow, inherit_dn,
)
from app.opt_solver.network_math_model.solution_logger import log_solution_ifs_phase, log_ifs_summary
from app.opt_solver.network_math_model.export_model import export_to_gms, export_to_nl

# q has no capacity bounds to scale with; flat tolerance shared with _get_directions
Q_DIR_TOL = 1e-4

# util/util_ref above this is unambiguous (empirically ~22/58 candidate edges sit
# exactly at 1.0 in Phase 1) — skip the soft-band test and commit directly to keep
# Phase 2/3 small.
HARD_EXPAND_UTIL = 0.99
THRESHOLD_UTIL = 0.85


def _clamp_to_bounds(var_src, var_dst):
    """Return src value clamped to dst bounds to avoid out-of-bounds warnings."""
    val = var_src.value
    if val is None:
        return val
    if var_dst.lb is not None:
        val = max(val, var_dst.lb)
    if var_dst.ub is not None:
        val = min(val, var_dst.ub)
    return val


def _fix_expand(var, value):
    """Fix var to value, expanding bounds first if value falls outside them."""
    if var.ub is not None and value > var.ub:
        var.setub(value)
    if var.lb is not None and value < var.lb:
        var.setlb(value)
    var.fix(value)


def _check_feasibility(model, tol: float = 1e-6) -> list:
    violations = []
    for con in model.component_data_objects(pyo.Constraint, active=True):
        body = pyo.value(con.body, exception=False)
        if body is None:
            continue
        if con.lb is not None and body < con.lb - tol:
            violations.append((con.name, 'lb', con.lb, body))
        if con.ub is not None and body > con.ub + tol:
            violations.append((con.name, 'ub', con.ub, body))
    return violations


def _obj_val(model) -> float:
    for obj in model.component_data_objects(pyo.Objective, active=True):
        v = pyo.value(obj, exception=False)
        return v if v is not None else float('nan')
    return float('nan')


def _fix_structural_vars(
    model_new,
    model_old,
    pw_retrofit: bool,
    epar_elec: str = 'selective_upper',
    fix_t: bool = False,
    fix_epar: bool = False,
    fix_elec: bool = False,
    fix_pe_dir: bool = False,
    fix_q_dir: bool = False,
    fix_dn: bool = False,
    inherit_dn_ref: bool = False,
    param: NetworkParams | None = None,
    phase_3_model=None,
) -> list[str]:
    """Transfer solution information from model_old into model_new.

    model_new: model to be modified (destination).
    model_old: model providing solution values (source).
    phase_3_model: optional Phase 3 model from a previous iteration; when available,
        its util_ref becomes the authoritative signal in selective_upper (see below).

    fix_t:
        Fix t (technology binaries), x_retro and b_lshp_expand from model_old.
    fix_epar:
        Fix epar according to epar_elec strategy:
        'selective_upper' — decisive = max(util, util_ref) once util_ref is available
                            (Phase 3 of the previous iteration), else util (iteration 1
                            only). Taking the max guards against both util_ref being
                            stale/biased-low and util alone over-reporting at mesh
                            points — cheaper to over- than under-provision:
                              decisive ≥ HARD_EXPAND_UTIL (0.99) → fix(val+1),
                              decisive ≥ threshold                → [val, val+1],
                              decisive < threshold                → mirrored contract
                                                                     test below, else
                                                                     fix(val).
                            threshold = max(0.85, val/(val+1)), regardless of whether
                            util_ref is available.
                            Below threshold and util_ref available, the same test
                            re-runs one cable down (decisive_low, threshold_low on
                            val-1) to decide fix(val-1) / [val-1, val] / fix(val).
        'upper'           — all active cables fixed to val+1.
        'inherit'         — epar read directly from model_old (Phase 2 values).
        'max'             — all active cables fixed to their own ub (epar_0 + par_max_e);
                            diagnostic only, tells whether cable capacity is the binding side.
    fix_elec:
        Fix P_e and U to exact values from model_old.
    fix_pe_dir:
        Set one-sided bounds on P_e in model_new from model_old values (5% threshold).
    fix_q_dir:
        Set one-sided bounds on q in model_new from model_old q values (Q_DIR_TOL).
        Only backbone edges gain anything — O4 already bounds cluster and source edges.
    fix_dn:
        Resize each pipe in model_new to the smallest DN class covering the flow in
        model_old; requires param.
    inherit_dn_ref:
        Take the DN classes from model_old as pipe reference, but keep the permissive
        reference flow bound; requires param.

    Returns a list of human-readable lines describing what was changed, for logging.
    """
    summary: list[str] = []
    # --- t and x_retro ---
    if fix_t:
        dh_on = False
        for (v, tec) in model_old.t:
            src = model_old.t[v, tec]
            # user-fixed vars (is_fixed=True) keep exact value; free binary solver results are rounded
            val = src.value if src.is_fixed() else round(src.value)
            if 0.0 < val < 1.0:
                model_new.t[v, tec].domain = pyo.NonNegativeReals
            model_new.t[v, tec].fix(val)
            if tec == 'dh' and val > 0:
                dh_on = True

        if model_new.find_component('b_lshp_expand'):
            model_new.b_lshp_expand.fix(1 if dh_on else 0)

        if pw_retrofit:
            for v in model_old.x_retro1:
                model_new.x_retro1[v].fix(_clamp_to_bounds(model_old.x_retro1[v], model_new.x_retro1[v]))
                model_new.x_retro2[v].fix(_clamp_to_bounds(model_old.x_retro2[v], model_new.x_retro2[v]))
        else:
            for v in model_old.x_retro:
                model_new.x_retro[v].fix(_clamp_to_bounds(model_old.x_retro[v], model_new.x_retro[v]))

        n_dh = sum(1 for (v, tec) in model_old.t if tec == 'dh' and (model_old.t[v, tec].value or 0) > 0.5)
        summary.append(f"t: fixed {len(model_old.t)} vars ({n_dh} dh), b_lshp_expand={'1' if dh_on else '0'}")

    # --- epar ---
    if fix_epar:
        edges_expand, edges_contract, edges_soft, edges_val, edges_other = [], [], [], [], []
        for (l, carrier) in model_old.epar:
            val = round(model_old.epar[l, carrier].value)
            if carrier == 'elec' and val > 0 and not model_old.epar[l, carrier].is_fixed():
                if epar_elec == 'selective_upper':
                    p_in = model_old.P_e[(l, 'f_in')]
                    # Use actual cable capacity (max of |lb|, |ub|) so that edges
                    # with setub(0) from direction-fixing still get correct utilisation.
                    p_cap = max(abs(p_in.ub or 0), abs(p_in.lb or 0))
                    if p_cap > 0 and p_in.value is not None:
                        util = abs(p_in.value) / p_cap
                        # Phase 3 (prev) cross-check; None (iteration 1) means soft-band.
                        # Recover the epar-independent load Phase 3 actually carried
                        # (P_e_ref is per-cable) and re-normalize against the candidate
                        # `val`, not val_ref — otherwise util_ref just reports how loaded
                        # the cable count Phase 3 happened to have already was, which is
                        # circular whenever val_ref != val (e.g. after a prior expansion).
                        util_ref = None
                        if phase_3_model is not None and (l, 'f_in') in phase_3_model.P_e:
                            p_ref = phase_3_model.P_e[l, 'f_in']
                            val_ref = round(phase_3_model.epar[l, carrier].value or 0)
                            if val_ref > 0 and p_ref.value is not None:
                                total_ref = abs(p_ref.value) * val_ref
                                util_ref = total_ref / (val * p_cap)
                        # Below threshold, val+1 can't help — fix val. At/above, let
                        # Phase 2/3 decide (real physics beats Phase 1's lossless guess).
                        # 0.85 floor always: with the DC approximation, Phase 1's
                        # own util is trustworthy even without a Phase 3 cross-check. Fewer
                        # soft-banded edges makes each Phase 2 solve cheaper; measured net
                        # win at 0.9 on ifs/hp/base (~2x faster total despite +1 iteration).
                        threshold = max(THRESHOLD_UTIL, val / (val + 1))
                        # Once util_ref is available, take the higher of the two: util_ref
                        # can be stale (topology drifted since the referenced Phase 3) or
                        # under-report a genuine mesh split (DC approximation's dropped
                        # U² term biases the split ratio at loop points); util alone can
                        # over-report at the same mesh points. Both errors are cheap to
                        # over-provision against, expensive to under-provision against.
                        decisive = util #max(util, util_ref) if util_ref is not None else util
                        util_ref_str = f"{util_ref:.3f} (val_ref={val_ref})" if util_ref is not None else "n/a"
                        line = (f"epar[edge {l}, elec]: val={val} util={util:.3f} util_ref={util_ref_str} "
                                f"threshold={threshold:.3f} decisive={decisive:.3f}")
                        if decisive >= HARD_EXPAND_UTIL:
                            _fix_expand(model_new.epar[l, carrier], val + 1)
                            edges_expand.append(l)
                            summary.append(f"{line} -> expand to {val + 1}")
                        elif decisive >= threshold:
                            model_new.epar[l, carrier].setub(val + 1)
                            model_new.epar[l, carrier].setlb(val)
                            edges_soft.append(l)
                            summary.append(f"{line} -> soft-band [{val}, {val + 1}]")
                        else:
                            # Mirror of the expand test, one cable down. Needs
                            # util_ref: Phase 1's own util can't tell whether
                            # val-1 still carries the load (val was already its
                            # own lossless minimum).
                            lb = model_new.epar[l, carrier].lb or 1
                            if util_ref is not None and val - 1 >= lb:
                                threshold_low = max(THRESHOLD_UTIL, (val - 1) / val)
                                # Use the same max(util, util_ref) basis as the upward
                                # test — a contraction should not fire on a stale/biased
                                # util_ref alone while the current util disagrees.
                                decisive_low = decisive * val / (val - 1)
                                low = f"threshold_low={threshold_low:.3f} decisive_low={decisive_low:.3f}"
                                if decisive_low < threshold_low:
                                    _fix_expand(model_new.epar[l, carrier], val - 1)
                                    edges_contract.append(l)
                                    summary.append(f"{line} -> contract to {val - 1} ({low})")
                                elif decisive_low < HARD_EXPAND_UTIL:
                                    model_new.epar[l, carrier].setub(val)
                                    model_new.epar[l, carrier].setlb(val - 1)
                                    edges_soft.append(l)
                                    summary.append(f"{line} -> soft-band [{val - 1}, {val}] ({low})")
                                else:
                                    _fix_expand(model_new.epar[l, carrier], val)
                                    edges_val.append(l)
                                    summary.append(f"{line} -> keep {val} ({low})")
                            else:
                                _fix_expand(model_new.epar[l, carrier], val)
                                edges_val.append(l)
                                summary.append(f"{line} -> keep {val} (no downward test: {'no util_ref' if util_ref is None else 'at baseline'})")
                    else:
                        _fix_expand(model_new.epar[l, carrier], val)
                        edges_val.append(l)
                elif epar_elec == 'upper':
                    _fix_expand(model_new.epar[l, carrier], val + 1)
                    edges_expand.append(l)
                elif epar_elec == 'inherit':
                    _fix_expand(model_new.epar[l, carrier], round(model_old.epar[l, carrier].value))
                    edges_other.append(l)
                elif epar_elec == 'max':
                    ub = model_new.epar[l, carrier].ub
                    _fix_expand(model_new.epar[l, carrier], ub if ub is not None else val + 1)
                    edges_other.append(l)
            else:
                _fix_expand(model_new.epar[l, carrier], val)
                edges_other.append(l)

        summary.append(f"epar (elec, {epar_elec}): {len(edges_expand)} expanded, {len(edges_contract)} contracted, "
                        f"{len(edges_soft)} soft-band, {len(edges_val)} kept, {len(edges_other)} other/dh fixed "
                        f"(per-edge decisions above)")

    # --- diameter selection: resize pipes to the flow observed in model_old ---
    if fix_dn:
        before = {l: pyo.value(model_new.dn_selected[l]) for l in model_new.edge}
        select_dn_from_flow(model_new, model_old, param)
        changed = {l: (before[l], pyo.value(model_new.dn_selected[l])) for l in model_new.edge
                   if before[l] != pyo.value(model_new.dn_selected[l])}
        summary.append(f"dn: fix_dn resized {changed}")
    elif inherit_dn_ref:
        before = {l: pyo.value(model_new.dn_selected[l]) for l in model_new.edge}
        inherit_dn(model_new, model_old, param)
        changed = {l: (before[l], pyo.value(model_new.dn_selected[l])) for l in model_new.edge
                   if before[l] != pyo.value(model_new.dn_selected[l])}
        summary.append(f"dn: inherit_dn_ref resized {changed}")

    # --- fix P_e and U to exact values from model_old ---
    if fix_elec:
        n_pe = sum(1 for (l, flow) in model_old.P_e if model_old.P_e[l, flow].value is not None)
        n_u = sum(1 for b in model_old.U if model_old.U[b].value is not None)
        for (l, flow) in model_old.P_e:
            if model_old.P_e[l, flow].value is not None:
                model_new.P_e[l, flow].fix(_clamp_to_bounds(model_old.P_e[l, flow], model_new.P_e[l, flow]))
        for b in model_old.U:
            if model_old.U[b].value is not None:
                model_new.U[b].fix(_clamp_to_bounds(model_old.U[b], model_new.U[b]))
        summary.append(f"fix_elec: fixed {n_pe} P_e vars, {n_u} U vars")

    # --- one-sided P_e direction bounds from model_old ---
    if fix_pe_dir:
        edges_lb, edges_ub = [], []
        for (l, flow) in model_old.P_e:
            p_val = model_old.P_e[l, flow].value
            if p_val is None:
                continue
            p_var = model_old.P_e[l, flow]
            p_cap = max(abs(p_var.ub or 0), abs(p_var.lb or 0))
            threshold = max(1e-6, 0.05 * p_cap)
            if p_val > threshold:
                model_new.P_e[l, flow].setlb(0)
                edges_lb.append((l, flow))
            elif p_val < -threshold:
                model_new.P_e[l, flow].setub(0)
                edges_ub.append((l, flow))
        summary.append(f"fix_pe_dir: lb=0 on {edges_lb}, ub=0 on {edges_ub}")

    # --- one-sided q direction bounds from model_old (q sign == v sign since A > 0) ---
    if fix_q_dir and model_old.find_component('q') and model_new.find_component('q'):
        edges_lb, edges_ub = [], []
        for (l, d) in model_old.q:
            q_val = model_old.q[l, d].value or 0.0
            if q_val > Q_DIR_TOL:
                model_new.q[l, d].setlb(0)
                edges_lb.append((l, d))
            elif q_val < -Q_DIR_TOL:
                model_new.q[l, d].setub(0)
                edges_ub.append((l, d))
        summary.append(f"fix_q_dir: lb=0 on {edges_lb}, ub=0 on {edges_ub}")

    return summary


def _inherit_params(
    param: NetworkParams,
    model_old,
    inherit_p_ret: bool = False,
    inherit_T_mean: bool = False,
) -> NetworkParams:
    """Derive this iteration's param from the previous Phase 3 solution.

    param: base param (unchanged fields keep their default value).
    model_old: previous Phase 3 model to read observed values from.

    inherit_p_ret:
        Override p_ret with the plant return pressure observed in model_old.
        Phase 1/2 fix Δp at p_inj - p_ret (design value); Phase 3 leaves it free.
    inherit_T_mean:
        Override T_mean_s/T_mean_r with the boundary temperatures observed in model_old
        (T_boundary_dem/T_boundary_inj already pin these at demand/injection nodes).
        Only nodes with active DH flow are averaged — an unbuilt edge leaves T_e
        unconstrained and it rests on a bound (cf. Schritt 8, point 8i).
    """
    updates = {}
    if inherit_p_ret:
        vals = [model_old.p[(b, 'h_return')].value for b in model_old.injvertex['dh']]
        vals = [v for v in vals if v is not None]
        if vals:
            updates['p_ret'] = sum(vals) / len(vals)

    if inherit_T_mean:
        vals_s = [model_old.T[(b, 'h_supply')].value for b in model_old.demvertex['dh']
                  if (model_old.t[(b, 'dh')].value or 0) > Q_DIR_TOL]
        vals_s = [v for v in vals_s if v is not None]
        if vals_s:
            updates['T_mean_s'] = sum(vals_s) / len(vals_s)

        vals_r = [model_old.T[(b, 'h_return')].value for b in model_old.injvertex['dh']
                  if (model_old.injload_T[b].value or 0) > Q_DIR_TOL]
        vals_r = [v for v in vals_r if v is not None]
        if vals_r:
            updates['T_mean_r'] = sum(vals_r) / len(vals_r)

    if not updates:
        return param
    return param.model_copy(update=updates)


def _solve_and_log(model, phase: int, iteration: int, param_i: NetworkParams,
                    user_input: InputUserNetwork | None, fix_summary: list[str] | None,
                    save_solution: bool):
    """solve_model wrapper that logs the phase transition even on infeasibility.

    SolverInfeasibleError carries the failed solve's result (networkmodel.py:1365),
    so the fix_summary — the only place showing what got fixed into a failing phase —
    is still written before the exception propagates and aborts the run.
    """
    try:
        model, result = solve_model(model, solver='scip')
    except SolverInfeasibleError as e:
        if save_solution and e.result is not None:
            log_solution_ifs_phase(model, e.result, user_input, iteration=iteration, phase=phase,
                                    param=param_i, fix_summary=fix_summary)
        raise
    if save_solution:
        log_solution_ifs_phase(model, result, user_input, iteration=iteration, phase=phase,
                                param=param_i, fix_summary=fix_summary)
    return model, result


def _get_discrete_state(model) -> dict:
    """Return the discrete technology decision: t, epar and dn_selected, rounded.

    Exact-equality-safe (integers/strings), unlike a continuous-variable snapshot
    that needs direction thresholds and can miss repeats to floating-point noise.
    """
    state = {}
    for key, var in model.t.items():
        state[('t', key)] = round(var.value) if var.value is not None else None
    for key, var in model.epar.items():
        state[('epar', key)] = round(var.value) if var.value is not None else None
    for l in model.edge:
        state[('dn', l)] = pyo.value(model.dn_selected[l])
    return state


def _state_diff_keys(old: dict, new: dict) -> set:
    return {k for k in new if old.get(k) != new[k]}


def _format_state_diff(diff_keys: set) -> str:
    changed_t = sorted(k[1] for k in diff_keys if k[0] == 't')
    changed_epar_dh = sorted(k[1][0] for k in diff_keys if k[0] == 'epar' and k[1][1] == 'dh')
    changed_epar_elec = sorted(k[1][0] for k in diff_keys if k[0] == 'epar' and k[1][1] == 'elec')
    changed_dn = sorted(k[1] for k in diff_keys if k[0] == 'dn')
    return (f"t: {len(changed_t)} {changed_t}, "
            f"epar(dh): {len(changed_epar_dh)} edges {changed_epar_dh}, "
            f"epar(elec): {len(changed_epar_elec)} edges {changed_epar_elec}, "
            f"dn: {len(changed_dn)} edges {changed_dn}")


def _get_pe_signs(model) -> dict:
    """Return the sign of P_e per (edge, flow), tolerance-gated like fix_q_dir."""
    signs = {}
    for key in model.P_e:
        val = model.P_e[key].value or 0.0
        signs[key] = 1 if val > Q_DIR_TOL else -1 if val < -Q_DIR_TOL else 0
    return signs


def _diff_pe_edges(old: dict, new: dict) -> list:
    """Edges (not flow-keyed) where the P_e sign differs on f_in or f_out."""
    return sorted({k[0] for k in new if old.get(k) != new[k]})


def _run_full_model_benchmark(
    net: InputGridNetwork,
    param: NetworkParams,
    best_model_3,
    best_iter: int,
    pw_retrofit: bool,
    hp_cost_mode: str,
    user_input: InputUserNetwork | None,
    source_to_transformer: dict[int, int] | None,
    time_limit: float,
    save_solution: bool,
) -> None:
    """Solve the full MIQCP once — DN fixed from the best Phase 3, everything else free.

    Diagnostic only, does not affect the returned solution: gives a runtime comparison
    against the three-phase heuristic and, via SCIP's dual bound at the time limit, a
    lower bound on the true optimum.
    """
    print(f"\n--- Full model benchmark (DN from best Iter {best_iter}, time limit {time_limit:.0f}s) ---")
    model_full = build_model(net, param, pr_model_e=True, pr_model_dh=True,
                              pw_retrofit=pw_retrofit, hp_cost_mode=hp_cost_mode,
                              user_input=user_input, source_to_transformer=source_to_transformer)
    inherit_dn(model_full, best_model_3, param, permissive=False)
    fix_summary = [f"dn: inherited from best Iter {best_iter} (non-permissive, own class capacity)"]

    try:
        model_full, result_full = solve_model(model_full, solver='scip',
                                               extra_options={'limits/time': time_limit})
    except SolverInfeasibleError as e:
        print(f"  [Benchmark] no incumbent ({e.termination_condition})")
        if save_solution and e.result is not None:
            log_solution_ifs_phase(model_full, e.result, user_input, iteration=best_iter, phase=4,
                                    param=param, fix_summary=fix_summary)
        return

    print(f"  [Benchmark] objective={_obj_val(model_full):.4f} M€/a "
          f"vs three-phase best={_obj_val(best_model_3):.4f} M€/a, "
          f"solve time={getattr(result_full.solver, 'time', 0.0):.1f}s")

    if save_solution:
        log_solution_ifs_phase(model_full, result_full, user_input, iteration=best_iter, phase=4,
                                param=param, fix_summary=fix_summary)


def solve_current_network_two_phase(
    net: InputGridNetwork,
    param: NetworkParams,
    pw_retrofit: bool = False,
    hp_cost_mode: str = 'fix',
    max_iter: int = 1,
    user_input: InputUserNetwork | None = None,
    source_to_transformer: dict[int, int] | None = None,
    save_solution: bool = False,
    full_model_benchmark: bool = False,
    full_model_time_limit: float = 1800,
    export_model_to_gms: bool = False,
) -> OutputNetwork:
    iter_log = []
    all_models_3 = []
    all_states = []
    prev_model_3 = None
    prev_state = None
    prev_pe = None

    for i in range(max_iter):
        # carry Phase 3 observations into this iteration's param (e.g. plant Δp)
        param_i = param if i == 0 else _inherit_params(param, prev_model_3, inherit_p_ret=True, inherit_T_mean=True)

        # Phase 1: MILP (linear DH) — finds discrete topology quickly
        model_lin = build_model(net, param_i, pr_model_e=False, pr_model_dh=False,
                                pw_retrofit=pw_retrofit, hp_cost_mode=hp_cost_mode,
                                user_input=user_input, source_to_transformer=source_to_transformer)
        fix_summary_1 = None
        if i > 0:
            # Re-inform Phase 1 with P_e directions and the DN sizing from the previous
            # Phase 3. No fix_q_dir: Phase 1 already has the DH mass balance, so pinning
            # backbone flow directions would only lock in the previous source-to-cluster
            # assignment and could block a cluster from switching to DH.
            fix_summary_1 = _fix_structural_vars(model_lin, prev_model_3, pw_retrofit,
                                 fix_t=False, fix_epar=False,
                                 fix_pe_dir=False, fix_q_dir=False,
                                 inherit_dn_ref=True, param=param_i)
        print(f"\n--- Iteration {i + 1} | Phase 1 ---")
        model_lin, result_lin = _solve_and_log(model_lin, phase=1, iteration=i + 1, param_i=param_i,
                                                user_input=user_input, fix_summary=fix_summary_1,
                                                save_solution=save_solution)

        # Phase 2: small electric NLP — Ohm's law active, DH linear.
        # Determines physically correct P_e directions and epar for Phase 3.
        model_2 = build_model(net, param_i, pr_model_e=True, pr_model_dh=False,
                               pw_retrofit=pw_retrofit, hp_cost_mode=hp_cost_mode,
                               user_input=user_input, source_to_transformer=source_to_transformer)
        fix_summary_2 = _fix_structural_vars(model_2, model_lin, pw_retrofit,
                             fix_t=True, fix_epar=True, epar_elec='selective_upper',
                             phase_3_model=prev_model_3)
        print(f"\n--- Iteration {i + 1} | Phase 2 ---")
        model_2, result_2 = _solve_and_log(model_2, phase=2, iteration=i + 1, param_i=param_i,
                                            user_input=user_input, fix_summary=fix_summary_2,
                                            save_solution=save_solution)

        # Phase 3: pure DH NLP — all structural and electric variables fixed from Phase 2.
        # t, epar, x_retro carry Phase 1 values (fixed there); P_e/U come from Phase 2 NLP.
        # Fixing P_e/U avoids SCIP OBBT errors on bilinear Ohmic terms → pure DH NLP.
        # p_ret is unaffected here: Phase 3 leaves the plant return pressure free (networkmodel.py:1096).
        model_3 = build_model(net, param_i, pr_model_e=True, pr_model_dh=True,
                               pw_retrofit=pw_retrofit, hp_cost_mode=hp_cost_mode,
                               user_input=user_input, source_to_transformer=source_to_transformer)
        if export_model_to_gms:
            # unfixed Phase 3 model, before Phase 2 values get transferred in below
            export_to_gms(model_3, user_input, iteration=i + 1, phase=3)
            export_to_nl(model_3, user_input, iteration=i + 1, phase=3)
            export_to_nl(model_3, user_input, linearize_bilinear=True, iteration=i + 1, phase=3)
        fix_summary_3 = _fix_structural_vars(model_3, model_2, pw_retrofit,
                             fix_t=True, fix_epar=True, epar_elec='inherit',
                             fix_elec=True, fix_dn=True, fix_q_dir=False, param=param_i)
        print(f"\n--- Iteration {i + 1} | Phase 3 ---")
        model_3, result_3 = _solve_and_log(model_3, phase=3, iteration=i + 1, param_i=param_i,
                                            user_input=user_input, fix_summary=fix_summary_3,
                                            save_solution=save_solution)

        feasible = len(_check_feasibility(model_3)) == 0
        curr_state = _get_discrete_state(model_3)

        # closest_n == 0 means an exact repeat — the old convergence check was this
        # search's special case (distance to the most recent state == 0).
        closest_iter, closest_n = None, None
        for j, s in enumerate(all_states):
            n = len(_state_diff_keys(s, curr_state))
            if closest_n is None or n < closest_n:
                closest_iter, closest_n = j + 1, n

        curr_pe = _get_pe_signs(model_3)
        pe_vs_prev = _diff_pe_edges(prev_pe, curr_pe) if prev_pe is not None else None
        pe_vs_closest = _diff_pe_edges(_get_pe_signs(all_models_3[closest_iter - 1]), curr_pe) \
            if closest_iter is not None else None

        all_models_3.append(model_3)
        prev_model_3 = model_3
        iter_log.append({
            'obj1': _obj_val(model_lin), 't1': getattr(result_lin.solver, 'time', 0.0),
            'obj2': _obj_val(model_2),   't2': getattr(result_2.solver,   'time', 0.0),
            'obj3': _obj_val(model_3),   't3': getattr(result_3.solver,   'time', 0.0),
            'feasible': feasible,
            'vs_prev': _format_state_diff(_state_diff_keys(prev_state, curr_state)) if prev_state is not None else None,
            'closest_iter': closest_iter,
            'closest_n': closest_n,
            'vs_closest': _format_state_diff(_state_diff_keys(all_states[closest_iter - 1], curr_state)) if closest_iter is not None else None,
            'pe_vs_prev': pe_vs_prev,
            'pe_vs_closest': pe_vs_closest,
            'p_ret': param_i.p_ret,
            'T_mean_s': param_i.T_mean_s,
            'T_mean_r': param_i.T_mean_r,
        })
        prev_state = curr_state
        prev_pe = curr_pe

        if closest_n == 0:
            print(f"  [Converged] Technology decision matches Iter {closest_iter} — stopping after iteration {i + 1}.")
            break
        all_states.append(curr_state)

    best_model_3 = min(all_models_3, key=_obj_val)
    best_iter = all_models_3.index(best_model_3) + 1

    print("\n=== Iterative Solve Summary ===")
    for idx, e in enumerate(iter_log):
        status = "feasible" if e['feasible'] else "not feasible"
        best_marker = " *" if idx + 1 == best_iter else ""
        print(f"  Iter {idx + 1}: Phase 1 = {e['obj1']:.4f} M€ | Phase 2 = {e['obj2']:.4f} M€ | Phase 3 = {e['obj3']:.4f} M€ ({status}){best_marker}")

    if save_solution:
        log_ifs_summary(iter_log, user_input, best_iter)

    if full_model_benchmark:
        _run_full_model_benchmark(
            net=net, param=param, best_model_3=best_model_3, best_iter=best_iter,
            pw_retrofit=pw_retrofit, hp_cost_mode=hp_cost_mode,
            user_input=user_input, source_to_transformer=source_to_transformer,
            time_limit=full_model_time_limit, save_solution=save_solution,
        )

    annualized_costs = ['trafo', 'lshp', 'cable', 'cable_hc', 'hp', 'dh_install', 'dh_connect', 'pipe', 'retrofit', 'retrofit_fix']
    annuity_factors = build_annuity_factors(param)
    for alias, source in [('retrofit_fix', 'retrofit'), ('cable_hc', 'cable'), ('dh_connect', 'pipe')]:
        annuity_factors[alias] = annuity_factors[source]
    return store_model(best_model_3, annualized_costs, annuity_factors)
