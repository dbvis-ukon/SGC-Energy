import os

import pyomo.environ as pyo
# from pyscipopt import Model as ScipModel  # only needed for solve_mps_with_scip debug/verification, see below
from pyomo.core import ConcreteModel
from pyomo.core.expr import ProductExpression
from pyomo.core.expr.visitor import replace_expressions

from app.config.base_paths import DEBUG_MODEL_EXPORT_PATH
from app.data_models.input_grid_model import InputUserNetwork
from app.opt_solver.network_math_model.solution_logger import _derive_tech_label, _derive_variant

_DEBUG_DIR = str(DEBUG_MODEL_EXPORT_PATH)


def _debug_basename(user_input: InputUserNetwork | None,
                    iteration: int | None = None, phase: int | None = None) -> str:
    base = f'network_{_derive_tech_label(user_input)}_{_derive_variant(user_input)}'
    if iteration is not None and phase is not None:
        base += f'_{iteration}_{phase}'
    return base


# ---------------------------------------------------------------------------
# McCormick linearization helpers
# ---------------------------------------------------------------------------

def _is_var(node):
    return hasattr(node, 'is_binary') and hasattr(node, 'is_continuous')


def _is_binary(node):
    return _is_var(node) and node.is_binary()


def _is_continuous(node):
    return _is_var(node) and node.is_continuous()


def _collect_bilinear_products(expr, found):
    """Recursively collect (b_var, x_var, prod_expr) for all binary×continuous products."""
    if not hasattr(expr, 'args'):
        return
    if isinstance(expr, ProductExpression):
        args = list(expr.args)
        if len(args) == 2:
            a, b = args[0], args[1]
            if _is_binary(a) and _is_continuous(b):
                found.append((a, b, expr))
                return
            if _is_binary(b) and _is_continuous(a):
                found.append((b, a, expr))
                return
    for arg in expr.args:
        _collect_bilinear_products(arg, found)


def _linearize_binary_products(model: ConcreteModel) -> None:
    """Replace all binary×continuous products with exact McCormick linearization (in-place).

    For each unique (b, x) pair with b∈{0,1}, x∈[x_lo, x_hi], introduces w = b·x via:
      w >= x_lo · b
      w <= x_hi · b
      w >= x − x_hi · (1−b)
      w <= x − x_lo · (1−b)
    """
    all_products = []
    for c in model.component_data_objects(pyo.Constraint, active=True, descend_into=True):
        _collect_bilinear_products(c.body, all_products)
    for obj in model.component_data_objects(pyo.Objective, active=True, descend_into=True):
        _collect_bilinear_products(obj.expr, all_products)

    if not all_products:
        print("[mccormick] No binary×continuous products found.")
        return

    unique_pairs = {}
    pair_exprs = {}
    for b_var, x_var, prod_expr in all_products:
        key = (b_var.name, x_var.name)
        unique_pairs.setdefault(key, (b_var, x_var))
        pair_exprs.setdefault(key, []).append(prod_expr)

    print(f"[mccormick] {len(unique_pairs)} unique pairs, {len(all_products)} occurrences total")

    keys = list(unique_pairs.keys())
    n = len(keys)

    bounds = {}
    for key in keys:
        _, x_var = unique_pairs[key]
        x_lo = pyo.value(x_var.lb) if x_var.lb is not None else -1e6
        x_hi = pyo.value(x_var.ub) if x_var.ub is not None else 1e6
        bounds[key] = (x_lo, x_hi)

    idx = {key: i for i, key in enumerate(keys)}
    model._mc_w = pyo.Var(
        range(n),
        bounds=lambda m, i: (min(bounds[keys[i]][0], 0.0), max(bounds[keys[i]][1], 0.0)),
    )

    sub_map = {}
    for key in keys:
        w = model._mc_w[idx[key]]
        for prod_expr in pair_exprs[key]:
            sub_map[id(prod_expr)] = w

    def _replace_constraint(c):
        new_body = replace_expressions(c.body, sub_map)
        if c.equality:
            c.set_value(new_body == c.lower)
        elif c.lower is not None and c.upper is not None:
            c.set_value(pyo.inequality(c.lower, new_body, c.upper))
        elif c.lower is not None:
            c.set_value(new_body >= c.lower)
        else:
            c.set_value(new_body <= c.upper)

    for c in list(model.component_data_objects(pyo.Constraint, active=True, descend_into=True)):
        _replace_constraint(c)
    for obj in list(model.component_data_objects(pyo.Objective, active=True, descend_into=True)):
        obj.set_value(replace_expressions(obj.expr, sub_map))

    model._mc_con = pyo.ConstraintList()
    for key in keys:
        b_var, x_var = unique_pairs[key]
        x_lo, x_hi = bounds[key]
        w = model._mc_w[idx[key]]
        model._mc_con.add(w >= x_lo * b_var)
        model._mc_con.add(w <= x_hi * b_var)
        model._mc_con.add(w >= x_var - x_hi * (1 - b_var))
        model._mc_con.add(w <= x_var - x_lo * (1 - b_var))


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------

def export_to_gms(model: ConcreteModel, user_input: InputUserNetwork | None = None,
                  linearize_bilinear: bool = True,
                  iteration: int | None = None, phase: int | None = None) -> None:
    """Export Pyomo model to GAMS (.gms) and MPS format.

    With linearize_bilinear=True (default), binary×continuous products are replaced
    by exact McCormick linearizations first, yielding a MILP instead of MINLP.
    The linearization is applied to a clone so the original model is not modified.
    Also writes a parallel MPS file used by solve_mps_with_scip for verification.
    iteration/phase (both or neither): suffix the filename, as in solution_logger.
    """
    if linearize_bilinear:
        model = model.clone()
        _linearize_binary_products(model)

    os.makedirs(_DEBUG_DIR, exist_ok=True)
    basename = _debug_basename(user_input, iteration, phase)
    gms_path = os.path.join(_DEBUG_DIR, f'{basename}.gms')
    model.write(gms_path, format='gams', io_options={
        'symbolic_solver_labels': True,
        'warmstart': False,
    })
    # Remove solvelink=5 — requires gamscntr.dat (Pyomo/GAMS coupling), breaks standalone GAMS Studio
    with open(gms_path, 'r') as f:
        content = f.read()
    with open(gms_path, 'w') as f:
        f.write(content.replace('option solvelink=5;\n', ''))
    print(f"[export] GMS written to {gms_path}")

    mps_path = os.path.join(_DEBUG_DIR, f'{basename}_linearized.mps')
    model.write(mps_path, format='mps', io_options={'symbolic_solver_labels': True})
    print(f"[export] MPS written to {mps_path}")


def export_to_nl(model: ConcreteModel, user_input: InputUserNetwork | None = None,
                 linearize_bilinear: bool = False,
                 iteration: int | None = None, phase: int | None = None) -> None:
    """Export Pyomo model to AMPL .nl format.

    linearize_bilinear=False (default) keeps nonlinear/bilinear expressions as-is —
    the .nl format supports them natively (unlike .gms/.mps). With True, binary×
    continuous products are replaced by exact McCormick linearizations first (same
    as export_to_gms), written to a separate '_linearized.nl' file.
    iteration/phase (both or neither): suffix the filename, as in solution_logger.
    """
    if linearize_bilinear:
        model = model.clone()
        _linearize_binary_products(model)

    os.makedirs(_DEBUG_DIR, exist_ok=True)
    basename = _debug_basename(user_input, iteration, phase)
    suffix = '_linearized.nl' if linearize_bilinear else '.nl'
    nl_path = os.path.join(_DEBUG_DIR, f'{basename}{suffix}')
    model.write(nl_path, format='nl', io_options={'symbolic_solver_labels': True})
    print(f"[export] NL written to {nl_path}")


# ---------------------------------------------------------------------------
# Verification via SCIP
# ---------------------------------------------------------------------------

# def _write_scip_gms(scip: ScipModel, filename: str) -> None:
#     """Write current SCIP transformed problem to a GMS file in _DEBUG_DIR."""
#     path = os.path.join(_DEBUG_DIR, filename)
#     scip.setBoolParam('reading/gmsreader/replaceforbiddenchars', True)
#     scip.writeProblem(path, trans=True)
#     if os.path.exists(path):
#         print(f"[scip] Written {path}")
#     else:
#         print(f"[scip] WARNING: could not write {path}")
#
#
# def solve_mps_with_scip(mps_filename: str = 'network_linearized.mps', gap: float = 1e-4,
#                         export_presolved_gms: bool = False,
#                         export_root_node_gms: bool = False) -> None:
#     """Solve the MPS export of the linearized model with SCIP and print objective bounds.
#
#     export_presolved_gms: write network_presolved.gms after SCIP presolving.
#     export_root_node_gms: write network_root_node.gms after root node processing,
#                           then restart a fresh SCIP instance for the full solve.
#     """
#     mps_path = os.path.join(_DEBUG_DIR, mps_filename)
#     print(f"[scip] Reading {mps_path}")
#
#     scip = ScipModel()
#     scip.setRealParam('limits/gap', gap)
#     scip.readProblem(mps_path)
#     scip.presolve()
#
#     if export_presolved_gms:
#         _write_scip_gms(scip, 'network_presolved.gms')
#
#     if export_root_node_gms:
#         # Process only the root node, then capture the state (LP + cuts)
#         scip.setLongintParam('limits/nodes', 1)
#         scip.optimize()
#         _write_scip_gms(scip, 'network_root_node.gms')
#         print(f"[scip] Root node: primal={scip.getPrimalbound():.6f}, dual={scip.getDualbound():.6f}")
#         # Restart with a fresh instance for the full solve
#         print(f"[scip] Restarting full solve...")
#         scip = ScipModel()
#         scip.setRealParam('limits/gap', gap)
#         scip.readProblem(mps_path)
#
#     scip.optimize()
#     best = scip.getBestSol()
#     if best is None:
#         print("[scip] No solution found.")
#         return
#     print(f"[scip] Objective:    {scip.getSolObjVal(best):.6f}")
#     print(f"[scip] Primal bound: {scip.getPrimalbound():.6f}")
#     print(f"[scip] Dual bound:   {scip.getDualbound():.6f}")
#     print(f"[scip] Gap:          {scip.getGap():.2e}")
