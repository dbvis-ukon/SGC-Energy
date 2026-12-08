#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Jun 10 11:17:25 2025

@author: carl
"""

from app.data_models.input_grid_model import InputGridNetwork, NetworkParams, InputUserNetwork
from app.data_models.output_models import OutputNetwork
from app.opt_solver.network_math_model.export_model import export_to_gms, export_to_nl
from app.opt_solver.network_math_model.networkmodel import build_model, solve_model, store_model, build_annuity_factors
from app.opt_solver.network_math_model.solution_logger import log_solution_simple


def solve_current_network(net: InputGridNetwork, param: NetworkParams,
                          pr_model_e: bool = False, pr_model_dh: bool = False,
                          pw_retrofit: bool = False,
                          hp_cost_mode: str = 'fix',
                          export_model_to_gms: bool = False,
                          user_input: InputUserNetwork | None = None,
                          source_to_transformer: dict[int, int] | None = None,
                          save_solution: bool = False) -> OutputNetwork:
    model = build_model(net, param, pr_model_e=pr_model_e, pr_model_dh=pr_model_dh, pw_retrofit=pw_retrofit,
                        hp_cost_mode=hp_cost_mode, user_input=user_input, source_to_transformer=source_to_transformer)

    if export_model_to_gms:
        export_to_gms(model, user_input)
        export_to_nl(model, user_input)
        export_to_nl(model, user_input, linearize_bilinear=True)

    model, result = solve_model(model, solver='scip')

    if save_solution:
        log_solution_simple(model, result, user_input, param)

    annualized_costs = ['trafo', 'lshp', 'cable', 'cable_hc', 'hp', 'dh_install', 'dh_connect', 'pipe', 'retrofit',
                        'retrofit_fix']

    annuity_factors = build_annuity_factors(param)
    for alias, source in [('retrofit_fix', 'retrofit'), ('cable_hc', 'cable'), ('dh_connect', 'pipe')]:
        annuity_factors[alias] = annuity_factors[source]
    net_sol = store_model(model, annualized_costs, annuity_factors)

    return net_sol


if __name__ == "__main__":
    print(
        'hello, please call "solve_current_network" from the main so the datastore is loaded beforehand and you can pass the data')
