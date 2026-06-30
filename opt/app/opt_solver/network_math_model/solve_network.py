#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Jun 10 11:17:25 2025

@author: carl
"""

import os

from app.data_models.input_grid_model import InputGridNetwork, NetworkParams
from app.data_models.output_models import OutputNetwork, CleanNetworkOutput
from app.data_models.retrofit_model import RetrofitRawCostFunction
from app.data_provider.processing.processing_types import ClusterRetrofitCostFunctionMap
from app.data_provider.processing.postprocessing import build_clean_network_output
from app.opt_solver.network_math_model.networkmodel import build_model, solve_model, store_model, build_annuity_factors
from app.opt_solver.network_math_model.export_model import *

DEBUG_PRINT_CLEAN = True

# choose fix_tec: 'hp' | 'dh'
def solve_current_network(net: InputGridNetwork, param: NetworkParams, fix_tec: str | None = None,
                          pr_model_e: bool = False, pr_model_dh: bool = False,
                          pw_retrofit: bool = False,
                          hp_cost_mode: str = 'fix',
                          export_model_to_gms: bool = False) -> OutputNetwork:

    # build model
    model = build_model(net, param, pr_model_e=pr_model_e, pr_model_dh=pr_model_dh, pw_retrofit=pw_retrofit, hp_cost_mode=hp_cost_mode)

    # fix tec everywhere

    if fix_tec is not None:
        for b in model.demvertex_all:
            model.t[(b,fix_tec)].fix(1)

    #solve model
    model = solve_model(model, solver = 'scip')

    # store solution
    annualized_costs = ['trafo', 'pump', 'cable', 'hp', 'dh', 'pipe', 'retrofit', 'retrofit_fix']
    annuity_factors = build_annuity_factors(param)
    annuity_factors['retrofit_fix'] = annuity_factors['retrofit']
    net_sol = store_model(model, annualized_costs, annuity_factors)

    #export model
    if export_model_to_gms:
        filename = "network"
        eliminate_fixed_vardata(model)
        export_model(model,filename + ".txt")
        export_to_mod(model,filename= filename+".mod")
        convert_mod_to_gms(filename+".mod",filename+".gms")

    return net_sol

def solve_and_clean_network(
    net: InputGridNetwork,
    param: NetworkParams,
    cluster_cost_functions: ClusterRetrofitCostFunctionMap,
    retrofit_costs: list[RetrofitRawCostFunction],
    source_to_transformer: dict[int, int],
    fix_tec: str | None = None,
    pr_model_e: bool = False,
    pr_model_dh: bool = False,
    pw_retrofit: bool = True,
    hp_cost_mode: str = 'linear',
    export_model_to_gms: bool = False,
) -> CleanNetworkOutput:
    net_sol = solve_current_network(
        net=net, param=param, fix_tec=fix_tec,
        pr_model_e=pr_model_e, pr_model_dh=pr_model_dh,
        pw_retrofit=pw_retrofit, hp_cost_mode=hp_cost_mode,
        export_model_to_gms=export_model_to_gms,
    )
    result = build_clean_network_output(
        net_sol=net_sol,
        net_input=net,
        cluster_cost_functions=cluster_cost_functions,
        retrofit_costs=retrofit_costs,
        source_to_transformer=source_to_transformer,
        hp_cost_mode=hp_cost_mode,
    )

    if DEBUG_PRINT_CLEAN:
        _debug_dir = os.path.join(os.path.dirname(__file__), 'debug')
        os.makedirs(_debug_dir, exist_ok=True)
        with open(os.path.join(_debug_dir, 'clean_network_debug.json'), 'w') as _f:
            _f.write(result.model_dump_json(indent=2))

    return result


if __name__ == "__main__":
    print('hello, please call "solve_current_network" from the main so the datastore is loaded beforehand and you can pass the data')


    
    