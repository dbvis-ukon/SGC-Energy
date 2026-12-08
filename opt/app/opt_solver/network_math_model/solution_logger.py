"""Human-readable solver solution logging, controlled by save_solution parameter."""

import io
import os
from datetime import datetime

import pyomo.environ as pyo

from app.config.base_paths import DEBUG_SOLUTIONS_PATH
from app.data_models.input_grid_model import InputGridNetwork, InputUserNetwork, NetworkParams
from app.constants.network_defaults import DEFAULT_NETWORK_PARAMS

_DEBUG_DIR = str(DEBUG_SOLUTIONS_PATH)


def _obj_val(model) -> float:
    for obj in model.component_data_objects(pyo.Objective, active=True):
        v = pyo.value(obj, exception=False)
        return v if v is not None else float('nan')
    return float('nan')


def _derive_tech_label(user_input: InputUserNetwork | None) -> str:
    if user_input is None:
        return 'optimal'

    def _classify(t) -> str | None:
        if t is None:
            return None
        if t.dh >= 0.9999:
            return 'dh'
        if t.hp >= 0.9999:
            return 'hp'
        return 'mix'

    techs: set[str] = set()
    if tec := _classify(user_input.t):
        techs.add(tec)
    for c in user_input.cluster:
        if tec := _classify(c.t):
            techs.add(tec)

    if not techs:
        return 'optimal'
    if len(techs) == 1 and 'mix' not in techs:
        return techs.pop()
    return 'mix'


def _derive_variant(user_input: InputUserNetwork | None) -> str:
    if user_input is None:
        return 'base'
    has_extra = (
        user_input.x_retro_lb is not None
        or user_input.x_retro_ub is not None
        or user_input.x_retro_fix is not None
        or bool(user_input.cluster)
        or bool(user_input.provider)
    )
    return 'individual' if has_extra else 'base'


def _format_user_input(user_input: InputUserNetwork | None) -> str:
    if user_input is None:
        return '  (none — fully free optimization)\n'
    lines = []
    if user_input.t:
        lines.append(f'  global t:           dh={user_input.t.dh:.2f}  hp={user_input.t.hp:.2f}')
    if user_input.x_retro_lb is not None:
        lines.append(f'  global x_retro_lb:  {user_input.x_retro_lb:.3f}')
    if user_input.x_retro_ub is not None:
        lines.append(f'  global x_retro_ub:  {user_input.x_retro_ub:.3f}')
    if user_input.x_retro_fix is not None:
        lines.append(f'  global x_retro_fix: {user_input.x_retro_fix:.3f}')
    if user_input.cluster:
        lines.append(f'  cluster overrides ({len(user_input.cluster)}):')
        for c in user_input.cluster:
            parts = [f'id={c.id}']
            if c.t:
                parts.append(f't: dh={c.t.dh:.2f}/hp={c.t.hp:.2f}')
            if c.x_retro_lb is not None:
                parts.append(f'x_lb={c.x_retro_lb:.3f}')
            if c.x_retro_ub is not None:
                parts.append(f'x_ub={c.x_retro_ub:.3f}')
            if c.x_retro_fix is not None:
                parts.append(f'x_fix={c.x_retro_fix:.3f}')
            lines.append('    ' + '  '.join(parts))
    if user_input.provider:
        lines.append(f'  provider overrides ({len(user_input.provider)}):')
        for p in user_input.provider:
            parts = [f'id={p.id}']
            if not p.injection_elec:
                parts.append('elec=off')
            if not p.injection_dh:
                parts.append('dh=off')
            lines.append('    ' + '  '.join(parts))
    return '\n'.join(lines) + '\n' if lines else '  (no overrides)\n'


def _format_network_params(param: NetworkParams) -> str:
    def _diffs(current: dict, defaults: dict, prefix: str = '') -> list[str]:
        lines = []
        for k, v in current.items():
            key = f'{prefix}.{k}' if prefix else k
            d = defaults.get(k)
            if isinstance(v, dict):
                lines.extend(_diffs(v, d or {}, key))
            elif v != d:
                lines.append(f'  {key}: {d!r} → {v!r}')
        return lines

    diffs = _diffs(param.model_dump(), DEFAULT_NETWORK_PARAMS.model_dump())
    return '\n'.join(diffs) + '\n' if diffs else '  (all defaults)\n'


def _get_path(mode: str, tech: str, variant: str, iteration: int | None = None, phase: int | None = None) -> str:
    folder = os.path.join(_DEBUG_DIR, mode, tech)
    os.makedirs(folder, exist_ok=True)
    if mode == 'simple':
        name = f'solution_simple_{tech}_{variant}.txt'
    elif iteration is not None and phase is not None:
        name = f'solution_ifs_{tech}_{variant}_{iteration}_{phase}.txt'
    else:
        name = f'summary_ifs_{tech}_{variant}.txt'
    return os.path.join(folder, name)


def _format_model_stats(model) -> str:
    n_total = n_binary = n_integer = n_continuous = n_fixed = 0
    for v in model.component_data_objects(pyo.Var, active=True):
        n_total += 1
        if v.is_fixed():
            n_fixed += 1
        elif v.is_binary():
            n_binary += 1
        elif v.is_integer():
            n_integer += 1
        else:
            n_continuous += 1

    n_linear = n_quadratic = n_nonlinear = 0
    for con in model.component_data_objects(pyo.Constraint, active=True):
        try:
            deg = con.body.polynomial_degree()
            if deg is not None and deg <= 1:
                n_linear += 1
            elif deg == 2:
                n_quadratic += 1
            else:
                n_nonlinear += 1
        except Exception:
            n_nonlinear += 1
    n_constraints = n_linear + n_quadratic + n_nonlinear

    lines = [
        f'  variables:   {n_total - n_fixed} active  ({n_binary} binary, {n_integer} integer, {n_continuous} continuous) + {n_fixed} fixed',
        f'  constraints: {n_constraints} total  ({n_linear} linear, {n_quadratic} quadratic/bilinear, {n_nonlinear} nonlinear)',
    ]
    return '\n'.join(lines) + '\n'


def _write_header(f, mode: str, tech: str, variant: str, model, result, obj: float,
                  param: NetworkParams | None = None,
                  iteration: int | None = None, phase: int | None = None) -> None:
    phase_labels = {
        1: 'Phase 1 — MILP (lin_dh, lin_e)',
        2: 'Phase 2 — NLP_e (nonlin_e, lin_dh)',
        3: 'Phase 3 — NLP_dh (nonlin_dh, nonlin_e)',
        4: 'Full benchmark — MIQCP, DN fixed from best Phase 3, everything else free',
    }
    ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    if mode == 'simple':
        f.write(f'=== Solution: simple | tech={tech} | variant={variant} | {ts} ===\n\n')
    else:
        label = phase_labels.get(phase, f'Phase {phase}')
        f.write(f'=== Solution: ifs | tech={tech} | variant={variant} | Iter {iteration} | {label} | {ts} ===\n\n')

    f.write('--- Network Parameters (changes from defaults) ---\n')
    f.write(_format_network_params(param) if param is not None else '  (unknown)\n')
    f.write('\n--- Model Statistics ---\n')
    f.write(_format_model_stats(model))
    f.write('\n--- Solver Summary ---\n')
    f.write(str(result.solver))
    f.write(f'\n  objective:   {obj:.6f} M€/a\n\n')


def log_network_input(net: InputGridNetwork) -> None:
    os.makedirs(_DEBUG_DIR, exist_ok=True)
    path = os.path.join(_DEBUG_DIR, 'network_input.json')
    with open(path, 'w') as f:
        f.write(net.model_dump_json(indent=2))


def log_solution_simple(model, result, user_input: InputUserNetwork | None,
                        param: NetworkParams | None = None) -> None:
    tech = _derive_tech_label(user_input)
    variant = _derive_variant(user_input)
    path = _get_path('simple', tech, variant)

    with open(path, 'w') as f:
        _write_header(f, 'simple', tech, variant, model, result, _obj_val(model), param)
        f.write('--- User Input ---\n')
        f.write(_format_user_input(user_input))
        f.write('\n--- Model Solution ---\n')
        buf = io.StringIO()
        model.display(ostream=buf)
        f.write(buf.getvalue())



def _format_fix_summary(fix_summary: list[str] | None) -> str:
    if not fix_summary:
        return '  (no transition applied — first iteration)\n'
    return ''.join(f'  {line}\n' for line in fix_summary)


def log_solution_ifs_phase(model, result, user_input: InputUserNetwork | None,
                           iteration: int, phase: int,
                           param: NetworkParams | None = None,
                           fix_summary: list[str] | None = None) -> None:
    tech = _derive_tech_label(user_input)
    variant = _derive_variant(user_input)
    path = _get_path('ifs', tech, variant, iteration, phase)

    with open(path, 'w') as f:
        _write_header(f, 'ifs', tech, variant, model, result, _obj_val(model), param, iteration, phase)
        f.write('--- User Input ---\n')
        f.write(_format_user_input(user_input))
        f.write('\n--- Phase Transition (fixed/bounded from previous phase) ---\n')
        f.write(_format_fix_summary(fix_summary))
        f.write('\n--- Model Solution ---\n')
        buf = io.StringIO()
        model.display(ostream=buf)
        f.write(buf.getvalue())



def log_ifs_summary(iter_log: list[dict], user_input: InputUserNetwork | None, best_iter: int) -> None:
    tech = _derive_tech_label(user_input)
    variant = _derive_variant(user_input)
    path = _get_path('ifs', tech, variant)

    with open(path, 'w') as f:
        f.write(f'=== IFS Summary | tech={tech} | variant={variant} ===\n\n')
        f.write('--- User Input ---\n')
        f.write(_format_user_input(user_input))
        f.write('\n--- Iteration Log ---\n')
        header = f'  {"Iter":<5} {"Ph1 obj (M€)":>14} {"Ph1 t":>7} {"Ph2 obj (M€)":>14} {"Ph2 t":>7} {"Ph3 obj (M€)":>14} {"Ph3 t":>7} {"Total t":>8} {"Feasible":>9}\n'
        f.write(header)
        f.write('  ' + '-' * (len(header) - 3) + '\n')
        total_all = 0.0
        for i, e in enumerate(iter_log):
            iter_total = e["t1"] + e["t2"] + e["t3"]
            total_all += iter_total
            marker = ' *' if i + 1 == best_iter else ''
            f.write(
                f'  {i+1:<5}'
                f' {e["obj1"]:>14.4f} {e["t1"]:>6.1f}s'
                f' {e["obj2"]:>14.4f} {e["t2"]:>6.1f}s'
                f' {e["obj3"]:>14.4f} {e["t3"]:>6.1f}s'
                f' {iter_total:>7.1f}s'
                f' {"yes" if e["feasible"] else "no":>9}'
                f'{marker}\n'
            )
        f.write(f'\n  Best: Iteration {best_iter} | Total: {total_all:.1f}s\n')

        f.write('\n--- State Changes (discrete technology decision) ---\n')
        for i, e in enumerate(iter_log):
            f.write(f'  Iter {i + 1}:\n')
            if e.get('vs_prev') is None:
                f.write('    first iteration\n')
            else:
                f.write(f'    vs prev (Iter {i}): {e["vs_prev"]}\n')
                if e['closest_n'] == 0:
                    f.write(f'    matches Iter {e["closest_iter"]} exactly → converged\n')
                elif e['closest_iter'] is not None:
                    f.write(f'    closest match: Iter {e["closest_iter"]} ({e["closest_n"]} vars differ): {e["vs_closest"]}\n')
                pe_prev = e.get('pe_vs_prev')
                f.write(f'    P_e direction vs prev (Iter {i}): {len(pe_prev)} edges {pe_prev}\n')
                pe_closest = e.get('pe_vs_closest')
                if pe_closest is not None:
                    f.write(f'    P_e direction vs closest (Iter {e["closest_iter"]}): {len(pe_closest)} edges {pe_closest}\n')

        f.write('\n--- Inherited Parameters (Phase 3 → next Phase 1) ---\n')
        for i, e in enumerate(iter_log):
            f.write(f'  Iter {i + 1}: p_ret={e["p_ret"]}, T_mean_s={e["T_mean_s"]}, T_mean_r={e["T_mean_r"]}\n')

