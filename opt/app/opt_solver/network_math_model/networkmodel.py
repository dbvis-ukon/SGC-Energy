#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Dec  8 15:11:09 2024

@author: carl
"""


import os

import numpy as np

import pyomo.environ as pyo
from pyomo.core import ConcreteModel
from pyomo.opt import SolverFactory
from itertools import product, chain
from collections import defaultdict


from app.data_models.input_grid_model import InputGridNetwork, NetworkParams
from app.opt_solver.network_math_model.analytic_funcs_model import * # pyomo.environ is imported here and needed!

from app.data_models.output_models import OutputNetwork, OutputCosts, OutputNetworkVertex, OutputNetworkEdge


DEBUG_PRINT_MODEL = True

######################### aux functions ######################################

def annuity(beta: int | float, delta: float) -> float:
    """Annuity factor: converts total investment to equivalent annual cost."""
    if delta == 0:
        return 1.0 / beta
    return delta * (1 + delta)**beta / ((1 + delta)**beta - 1)


def build_annuity_factors(param: NetworkParams) -> dict[str, float]:
    return {k: annuity(v, param.delta) for k, v in param.beta.model_dump().items()}


def find_same_start(edges):
    starts = defaultdict(list)

    # Populate the dictionary
    for l, (v_from, _) in edges.items():
        starts[v_from].append(l)

    # Generate result list without single values
    result = [list(zip(indices[:-1], indices[1:]))
        for indices in starts.values() if len(indices) > 1
    ]

    # Flatten the nested list
    return list(chain.from_iterable(result))


###############################################################################
############################ prepare date #####################################
###############################################################################

def build_model(net: InputGridNetwork, param: NetworkParams, pr_model_e: bool = False, pr_model_dh: bool = False, pw_retrofit: bool = False, hp_cost_mode: str = 'fix') -> ConcreteModel:

    # set parameters and new definitions
    
    # sets
    
    tec = ['hp','dh'] # technology for converting heat for the consumer
    energy = ['elec','heat'] # energy needed by consumer
    carrier = ['elec','dh'] # carrier providing energy
    flow = ['f_in', 'f_out'] # direction of flow (in, out)
    direction_dh = ['h_supply','h_return'] # direction of water in district heating networks
    costs_set = ['elec', 'heat', 'trafo', 'pump', 'cable', 'hp', 'dh', 'pipe', 'retrofit', 'retrofit_fix', 'total']
    
    # vertices
    
    injvertex = {}
    demvertex = {}
    intvertex = {}
    
    for c in carrier:
        injvertex[c] = [v.id for v in net.vertices if getattr(v, 'injection_'+c)]
        demvertex[c] = [v.id for v in net.vertices if getattr(v, 'demand_node')]
        intvertex[c] = np.intersect1d([v.id for v in net.vertices if not getattr(v, 'injection_'+c)],
                                      [v.id for v in net.vertices if not getattr(v, 'demand_node')])

    # edges
    edge_all = {l.id: [l.from_vertex_id,l.to_vertex_id ] for l in net.edges}
    edge_len = {l.id: l.length_km for l in net.edges}
    
    # loads
    
    # purely electric load (no heating, no hot water)  
    load = {}
    load['elec'] = {v.id: v.load_e_mw for v in net.vertices}
    
    # load for heating (independent of technology)
    load['heat'] = {v.id: v.load_h_mw for v in net.vertices}
    
    # electric energy consumption per year
    conspt = {}
    conspt['elec'] = {v.id: v.conspt_e_gwh_pa for v in net.vertices}
    
    # heat consumption per year
    conspt['heat'] = {v.id: v.conspt_h_gwh_pa for v in net.vertices}


    # parameters for electricity
    
    # resistance of electric edges
    res_e = {l.id: l.ohm_per_km for l in net.edges}
    
    # maximal electric load in MW on edge
    max_power = {l.id: param.elec_coef * param.WtoMW * param.u_mean * l.max_i_ka * 1000 for l in net.edges}
    
    # existing parallel cables
    epar_elec_0 = {l.id: l.parallel_elec for l in net.edges }

    # no electric cables allowed on edge
    no_elec = {l.id: True for l in net.edges if l.no_elec == True}

    # parameters for district heating

    # mean temperature in pipes
    alph = (param.T_ret-param.T_ext)/(param.T_ret+param.T_max-2*param.T_ext)
    T_mean_s = (param.pow_fac_dh*((alph-1)*param.T_ret+param.T_max)-alph*param.T_ret+param.T_ret)/(alph*(param.pow_fac_dh-1)+1)
    T_mean_r = ((param.pow_fac_dh-1)*alph*param.T_max+param.T_ret)/(alph*(param.pow_fac_dh-1)+1)

    # diameters of pipes in meter
    diam_dh = {l.id: l.diameter_dh_m for l in net.edges}
    A_dh = {l.id: (diam_dh[l.id]/2)**2*np.pi for l in net.edges}

    # maximal and minimal velocity in pipes
    v_max = {l.id: l.maxv_m_per_s for l in net.edges}
    v_min = np.zeros(len(edge_all))

    # Darcy friction factor pipes (depending on pipe!)
    lam = {l.id: (2*np.log10(diam_dh[l.id]*1000/l.roughness_dh_mm) + 1.138)**-2 for l in net.edges}

    # height above mean sea level
    height = {v.id:v.height_m_MSL for v in net.vertices}

    # U value of pipes (load loss) in MW/(mK)
    u_dh = {l.id: param.WtoMW * l.u_dh_w_per_mk for l in net.edges}

    # no pipes allowed on edge
    no_dh = {l.id: True for l in net.edges if l.no_dh == True}


    # parameters for buildings and retrofit

    #buildings per cluster
    cpc = {v.id: v.consumers_per_cluster for v in net.vertices}

    # maximum retrofit investment per demand node (M€), None if no cost function available
    x_retro_max = {v.id: v.retrofit_x_max for v in net.vertices if v.demand_node}

    # total fixed renovation costs per demand node (M€): scales proportionally with normalized x_retro in [0, 1]
    fix_cost_total = {v.id: v.retrofit_fix_cost_total for v in net.vertices if v.demand_node}

    # linear retrofit cost function coefficients, pre-scaled for normalized x_retro in [0, 1]:
    # load_h(x_norm) = retrofit_slope_hload * x_norm + retrofit_intercept_hload  (slope = m_orig * x_max, M€ absorbed)
    retrofit_slope_hload = {v.id: v.retrofit_cost_fn_linear_load[0] * x_retro_max[v.id] for v in net.vertices if v.demand_node and v.retrofit_cost_fn_linear_load}
    retrofit_intercept_hload = {v.id: v.retrofit_cost_fn_linear_load[1] for v in net.vertices if v.demand_node and v.retrofit_cost_fn_linear_load}

    # conspt_h(x_norm) = retrofit_slope_hconspt * x_norm + retrofit_intercept_hconspt  (slope pre-scaled)
    retrofit_slope_hconspt = {v.id: v.retrofit_cost_fn_linear[0] * x_retro_max[v.id] for v in net.vertices if v.demand_node and v.retrofit_cost_fn_linear}
    retrofit_intercept_hconspt = {v.id: v.retrofit_cost_fn_linear[1] for v in net.vertices if v.demand_node and v.retrofit_cost_fn_linear}

    # piecewise linear retrofit cost function coefficients, pre-scaled for normalized x_retro in [0, 1]:
    # xbreak_norm = x_break / x_max; slopes multiplied by x_max so constraints use x_norm directly
    # segment 1: load_h = slope1 * x_retro1 + intercept  for x_retro1 in [0, xbreak_norm]
    # segment 2: load_h = intercept + slope1 * xbreak_norm + slope2 * x_retro2  for x_retro2 in [0, 1 - xbreak_norm]
    retrofit_xbreak_norm  = {v.id: v.retrofit_cost_fn_piecewise_load[0] / x_retro_max[v.id]
                             for v in net.vertices if v.demand_node and v.retrofit_cost_fn_piecewise_load and x_retro_max[v.id]}
    retrofit_slope1_hload = {v.id: v.retrofit_cost_fn_piecewise_load[1] * x_retro_max[v.id] for v in net.vertices if v.demand_node and v.retrofit_cost_fn_piecewise_load}
    retrofit_intercept_pw_hload = {v.id: v.retrofit_cost_fn_piecewise_load[2] for v in net.vertices if v.demand_node and v.retrofit_cost_fn_piecewise_load}
    retrofit_slope2_hload = {v.id: v.retrofit_cost_fn_piecewise_load[3] * x_retro_max[v.id] for v in net.vertices if v.demand_node and v.retrofit_cost_fn_piecewise_load}
    retrofit_slope1_hconspt = {v.id: v.retrofit_cost_fn_piecewise[1] * x_retro_max[v.id] for v in net.vertices if v.demand_node and v.retrofit_cost_fn_piecewise}
    retrofit_intercept_pw_hconspt = {v.id: v.retrofit_cost_fn_piecewise[2] for v in net.vertices if v.demand_node and v.retrofit_cost_fn_piecewise}
    retrofit_slope2_hconspt = {v.id: v.retrofit_cost_fn_piecewise[3] * x_retro_max[v.id] for v in net.vertices if v.demand_node and v.retrofit_cost_fn_piecewise}

    # DH and HP cost parameters per demand node (M€)
    dh_cost_total = {v.id: v.dh_cost_total for v in net.vertices if v.demand_node and v.dh_cost_total is not None}
    hp_fix_cost_total = {v.id: v.hp_fix_cost_total for v in net.vertices if v.demand_node and v.hp_fix_cost_total is not None}

    # load-based HP cost function, pre-scaled for normalized x_retro in [0, 1]:
    # hp_cost_phi(x_norm) = hp_slope_phi * x_norm + hp_intercept_phi
    hp_slope_phi = {v.id: v.hp_cost_fn_linear[0] * x_retro_max[v.id] for v in net.vertices if v.demand_node and v.hp_cost_fn_linear and x_retro_max.get(v.id)}
    hp_intercept_phi = {v.id: v.hp_cost_fn_linear[1] for v in net.vertices if v.demand_node and v.hp_cost_fn_linear}

    # annuity factors per investment type
    beta_ann = build_annuity_factors(param)

    ###############################################################################
    ############################ begin of model ###################################
    ###############################################################################

    model = pyo.ConcreteModel()


    ########################## initialize sets ####################################

    model.tec = pyo.Set(initialize=tec)
    model.energy = pyo.Set(initialize=energy)
    model.carrier = pyo.Set(initialize=carrier)

    # vertices
    model.vertex = pyo.Set(initialize=[v.id for v in net.vertices])

    model.injvertex_all = pyo.Set(initialize=list(set(v for c in carrier for v in injvertex[c])))
    model.demvertex_all = pyo.Set(initialize=list(set(v for c in carrier for v in demvertex[c])))
    model.intvertex_all = pyo.Set(initialize=list(set(v for c in carrier for v in intvertex[c])))

    model.injvertex = pyo.Set(model.carrier,
                              within=model.injvertex_all,
                              initialize=injvertex)
    model.demvertex = pyo.Set(model.carrier,
                              within=model.demvertex_all,
                              initialize=demvertex)
    model.intvertex = pyo.Set(model.carrier,
                              within=model.intvertex_all,
                              initialize=intvertex)

    # edges
    model.edge = pyo.Set(initialize=[l.id for l in net.edges])

    # for electricity
    model.flow = pyo.Set(initialize=flow)

    #for district heating
    model.direction_dh = pyo.Set(initialize=direction_dh)

    model.costs_set = pyo.Set(initialize=costs_set)




    ###################### initialize variables ###################################

    # technology
    model.t = pyo.Var(model.demvertex_all,model.tec, domain=pyo.Binary)

    # demand

    # load after renovation and installing battaries
    # (battaries useful to decrease load?)
    model.rload = pyo.Var(model.demvertex_all, model.energy, domain=pyo.NonNegativeReals)
    model.cload = pyo.Var(model.demvertex_all, model.carrier, domain=pyo.NonNegativeReals)
    model.injload = pyo.Var(model.injvertex_all, model.carrier, domain=pyo.NonNegativeReals)

    # consumption after renovation and installing solar panels/battaries
    model.rconspt = pyo.Var(model.demvertex_all,model.energy, domain=pyo.NonNegativeReals)
    model.cconspt = pyo.Var(model.demvertex_all,model.carrier, domain=pyo.NonNegativeReals)
    model.injconspt = pyo.Var(model.injvertex_all, model.carrier, domain=pyo.NonNegativeReals)

    if pw_retrofit:
        # piecewise: two segment variables normalized to [0, 1], split at normalized breakpoint
        model.x_retro1 = pyo.Var(model.demvertex_all, domain=pyo.NonNegativeReals,
                                  bounds=lambda m, b: (0, retrofit_xbreak_norm.get(b, 0)))
        model.x_retro2 = pyo.Var(model.demvertex_all, domain=pyo.NonNegativeReals,
                                  bounds=lambda m, b: (0, max(0, 1.0 - retrofit_xbreak_norm.get(b, 0))))
    else:
        # linear: single investment variable normalized to [0, 1] (0 = no renovation, 1 = fully renovated)
        model.x_retro = pyo.Var(model.demvertex_all, domain=pyo.NonNegativeReals,
                                 bounds=lambda m, b: (0, 1.0))

    # costs
    model.costs = pyo.Var(model.costs_set, domain=pyo.NonNegativeReals)


    # variables for all energy carriers

    # how many parallel edges
    model.epar = pyo.Var(model.edge, model.carrier, bounds=(0, None), domain=pyo.Integers)

    # binary variable for building pipes
    for l in model.edge:
        model.epar[l,'dh'].domain = pyo.Binary
        #model.epar[l, 'dh'].setub(1)

    # types of edges (e.g. thinner/thicker edge)
    # model.etype = pyo.Var(model.edge,model.carrier, bounds = (0,None), domain=pyo.Integers)

    # variables for electricity

    # powerflow on edge
    model.P_e = pyo.Var(model.edge,model.flow,domain=pyo.Reals)

    # voltage at vertex
    model.U = pyo.Var(model.vertex, bounds = (param.u_min,param.u_max), domain=pyo.NonNegativeReals)

    # variables for district heating

    # pressure
    model.p = pyo.Var(model.vertex,model.direction_dh, bounds = (param.p_min,param.p_max), domain=pyo.Reals)

    # power flow
    model.P_dh = pyo.Var(model.edge,model.direction_dh,model.flow,domain=pyo.Reals)


    # pressure difference
    model.pbar = pyo.Var(model.edge,model.direction_dh, domain=pyo.Reals)

    # temperature
    model.T = pyo.Var(model.edge,model.direction_dh,model.flow,bounds = (0,120),domain=pyo.NonNegativeReals)

    #velocity
    model.v = pyo.Var(model.edge,model.direction_dh, domain = pyo.Reals)

    # loads for pressure and temperature at inj vertex
    model.injload_p = pyo.Var(model.injvertex['dh'],domain=pyo.NonNegativeReals)
    model.injload_T = pyo.Var(model.injvertex['dh'],bounds = (0,param.T_max),domain=pyo.NonNegativeReals)

    ########################## fix values for debug ################################

    # for b in model.demvertex_all:
    #     ub = x_retro_max.get(b)
    #     if ub is not None and ub > 0:
    #         model.x_retro[b].fix(ub)

    ########################## fix values from data ################################

    # lower bound = existing cables; upper bound = existing + par_max_e (breathing bound)
    for l in model.edge:
        lb = epar_elec_0[l]
        model.epar[l, 'elec'].setlb(lb)
        model.epar[l, 'elec'].setub(lb + param.par_max_e)

    # forbidden edges
    for l in no_elec:
        model.epar[l,'elec'].fix(0)

    for l in no_dh:
        model.epar[l, 'dh'].fix(0)

    # edge_len[12] = 0

    ########################## define constraints #################################

    # technology

    def tec_rule(model,b):
        return sum(model.t[(b,t)] for t in tec) == 1

    model.tec_rule = pyo.Constraint(model.demvertex_all,rule = tec_rule)


    #################### loads and consumption ####################################

    # energy loads after renovation
    if pw_retrofit:
        def rload_def(model, b, e):
            if e == 'elec':
                return model.rload[(b, e)] == load[e][b]
            if e == 'heat':
                return model.rload[(b, e)] == (retrofit_slope1_hload[b] * model.x_retro1[b]
                                               + retrofit_slope2_hload[b] * model.x_retro2[b]
                                               + retrofit_intercept_pw_hload[b])
    else:
        def rload_def(model, b, e):
            if e == 'elec':
                return model.rload[(b, e)] == load[e][b]
            if e == 'heat':
                return model.rload[(b, e)] == retrofit_slope_hload[b] * model.x_retro[b] + retrofit_intercept_hload[b]

    model.rload_def = pyo.Constraint(model.demvertex_all, model.energy, rule=rload_def)

    # energy consumption after renovation
    if pw_retrofit:
        def rconspt_def(model, b, e):
            if e == 'elec':
                return model.rconspt[(b, e)] == conspt[e][b]
            if e == 'heat':
                return model.rconspt[(b, e)] == (retrofit_slope1_hconspt[b] * model.x_retro1[b]
                                                 + retrofit_slope2_hconspt[b] * model.x_retro2[b]
                                                 + retrofit_intercept_pw_hconspt[b])
    else:
        def rconspt_def(model, b, e):
            if e == 'elec':
                return model.rconspt[(b, e)] == conspt[e][b]
            if e == 'heat':
                return model.rconspt[(b, e)] == retrofit_slope_hconspt[b] * model.x_retro[b] + retrofit_intercept_hconspt[b]

    model.rconspt_def = pyo.Constraint(model.demvertex_all, model.energy, rule=rconspt_def)

    # bounds for energy loads and consumption after renovation (load and conspt can be different due to approximation, starting points on y-axis differ)
    # for (b,e) in product(model.demvertex_all,model.energy):
    #     model.rload[(b, e)].setub(load[e][b])
    #     model.rconspt[(b,e)].setub(conspt[e][b])

    # loads by carrier
    def cload_def(model,b,s):
        if s == 'elec':
            return model.cload[(b,s)] == model.rload[(b,'elec')] +\
                                param.cop**(-1)*model.rload[(b,'heat')]*model.t[(b,'hp')]
        if s == 'dh':
            return model.cload[(b,s)] == model.rload[(b,'heat')]*model.t[(b,'dh')]

    model.cload_def = pyo.Constraint(model.demvertex_all,model.carrier, rule = cload_def)

    # consumption by carrier
    def cconspt_def(model,b,s):
        if s == 'elec':
            return model.cconspt[(b,s)] == model.rconspt[(b,'elec')] +\
                                param.cop**(-1)*model.rconspt[(b,'heat')]*model.t[(b,'hp')]
        if s == 'dh':
            return model.cconspt[(b,s)] == model.rconspt[(b,'heat')]*model.t[(b,'dh')]

    model.cconspt_def = pyo.Constraint(model.demvertex_all,model.carrier, rule = cconspt_def)

    # bounds for energy loads and consumption after renovation
    # for (b,s) in product(model.demvertex_all,model.carrier):
    #     if s == 'elec':
    #         model.cload[(b, s)].setub(load["elec"][b] + param.cop**(-1) * load["heat"][b])
    #         model.cconspt[(b,s)].setub(conspt["elec"][b] + param.cop**(-1) * conspt["heat"][b])
    #     if s == 'dh':
    #         model.cload[(b, s)].setub(load["heat"][b])
    #         model.cconspt[(b, s)].setub(conspt["heat"][b])

    # total consumption at injection vertex

    #electrity

    #consumption with cosphi
    def sum_cconspt_e(model):
        return sum(model.injconspt[(b,'elec')] for b in model.injvertex['elec']) ==\
            param.pow_fac_e**(-1) * sum(model.cconspt[(b,'elec')] for b in model.demvertex['elec'])

    model.sum_cconspt_e = pyo.Constraint(rule = sum_cconspt_e)

    #consumption with constant power factor
    def sum_cconspt_dh(model):
        return sum(model.injconspt[(b,'dh')] for b in model.injvertex['dh']) ==\
            param.pow_fac_dh**(-1) * sum(model.cconspt[(b,'dh')] for b in model.demvertex['dh'])

    model.sum_cconspt_dh = pyo.Constraint(rule = sum_cconspt_dh)


    ########################### electricity ######################################

    # fix voltage at the source nodes
    for b in model.injvertex['elec']:
        model.U[b].fix(param.u_max)

    # maximal power per line

    for (l,f) in product(model.edge,model.flow):
        model.P_e[(l,f)].setub(max_power[l]*param.mu_e)
        model.P_e[(l,f)].setlb(-max_power[l]*param.mu_e)

    if pr_model_e:

        # power resistance relation on electric edges

        def ohmic_law_in(model,l):
            return res_e[l]*edge_len[l]*model.P_e[(l,'f_in')] == param.WtoMW*model.U[edge_all[l][0]] *\
            (model.U[edge_all[l][0]]-model.U[edge_all[l][1]])

        model.ohmic_law_in = pyo.Constraint(model.edge,rule = ohmic_law_in)

        def ohmic_law_out(model,l):
            return res_e[l]*edge_len[l]*model.P_e[(l,'f_out')] == param.WtoMW*model.U[edge_all[l][1]] *\
            (model.U[edge_all[l][0]]-model.U[edge_all[l][1]])

        model.ohmic_law_out = pyo.Constraint(model.edge,rule = ohmic_law_out)

        # no loss at injection
        def no_loss_cable_inj(model, b):
            ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_from]
            if len(ls) > 1:
                raise Exception("Injection vertex ", b, " is not a boundary vertex")
            else:
                l = ls[0]
            return model.P_e[(l, 'f_in')] == model.P_e[(l, 'f_out')]
        model.no_loss_cable_inj = pyo.Constraint(model.injvertex['elec'], rule=no_loss_cable_inj)

    else:

        # fix voltage at demand and interior nodes
        for b in model.demvertex['elec'].union(model.intvertex['elec']):
            model.U[b].fix(param.u_mean)

        # no loss at cables
        def no_loss_cable(model,l):
            return model.P_e[(l,'f_in')] == model.P_e[(l,'f_out')]

        model.no_loss_cable = pyo.Constraint(model.edge,rule = no_loss_cable)


    # balance equation for electricity

    # interior vertices
    def balance_int_e(model,b):
        return sum(model.P_e[(l,'f_out')]*model.epar[(l,'elec')] for l in [l for l, (v_from, v_to) in edge_all.items() if b == v_to]) ==\
            sum(model.P_e[(l,'f_in')]*model.epar[(l,'elec')] for l in [l for l, (v_from, v_to) in edge_all.items() if b == v_from])

    model.balance_int_e = pyo.Constraint(model.intvertex['elec'],rule = balance_int_e)

    # demand vertices
    def balance_dem_e(model,b):
        ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_to]
        if len(ls) > 1:
            raise Exception("Demand vertex ",b," is not a boundary vertex" )
        else:
            l = ls[0]
        return model.cload[(b,'elec')] == model.P_e[(l,'f_out')]*model.epar[(l,'elec')]

    model.balance_dem_e = pyo.Constraint(model.demvertex['elec'],rule = balance_dem_e)

    # injection vertices

    if pr_model_e:

        def balance_inj_e(model,b):
            ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_from]
            if len(ls) > 1:
                raise Exception("Injection vertex ",b," is not a boundary vertex" )
            else:
                l = ls[0]
            return model.injload[(b,'elec')] ==\
            model.P_e[(l,'f_in')]*model.epar[(l,'elec')]

        model.balance_inj_e = pyo.Constraint(model.injvertex['elec'],rule = balance_inj_e)

    else:

        # only loss at injection
        def balance_inj_e(model,b):
            ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_from]
            if len(ls) > 1:
                raise Exception("Injection vertex ",b," is not a boundary vertex" )
            else:
                l = ls[0]
            return model.injload[(b,'elec')] ==\
            param.pow_fac_e**(-1) * model.P_e[(l,'f_in')]*model.epar[(l,'elec')]

        model.balance_inj_e = pyo.Constraint(model.injvertex['elec'],rule = balance_inj_e)

    # bounds for loads at injection nodes
    for b in model.injvertex['elec']:
        ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_from]
        l = ls[0]
        model.injload[(b, 'elec')].setub(max_power[l]*param.mu_e*param.par_max_e)


    ########################### district heating ##################################

    # maximal velocity in pipe
    for (l,d) in product(model.edge,model.direction_dh):
        model.v[(l,d)].setub(v_max[l]*param.mu_dh)
        model.v[(l,d)].setlb(-v_max[l]*param.mu_dh) # 0 or -v_max[l]*param.mu_dh

    # positive flow iff pipe is installed
    def positive_flow(model,l,d):
        return model.v[(l,d)] == model.epar[(l,'dh')]*model.v[(l,d)]

    model.positive_flow = pyo.Constraint(model.edge,model.direction_dh, rule = positive_flow)

    # pressure difference
    def press_diff_dh(model,l,d):
        return model.pbar[l,d] == model.p[(edge_all[l][0],d)] - model.p[(edge_all[l][1],d)]

    model.press_diff_dh = pyo.Constraint(model.edge,model.direction_dh, rule = press_diff_dh)

    # # minimal pressure difference at demand vertex
    # def mindeltap_dem_dh(model,b):
    #     return model.p[(b,'h_supply')] - model.p[(b,'h_return')] >= param.delta_p_min*model.t[(b,'dh')]

    # model.mindeltap_dem_dh = pyo.Constraint(model.demvertex['dh'],rule = mindeltap_dem_dh)

    # physical behavior in pipes

    if pr_model_dh:

        # pressure loss on pipes
        def pressure_loss_s(model,l):
                return param.bar_to_Pa * model.epar[(l,'dh')] * model.pbar[l,'h_supply'] == (param.rho/2) *\
                    (lam[l]/diam_dh[l]*edge_len[l]*1000+param.zeta) * model.v[(l,'h_supply')]**2 -\
                    model.epar[(l,'dh')] * param.rho*param.g*(height[edge_all[l][0]]-height[edge_all[l][1]]) # 1000: km to m

        model.pressure_loss_s = pyo.Constraint(model.edge, rule = pressure_loss_s)

        def pressure_loss_r(model,l):
                return - param.bar_to_Pa * model.epar[(l,'dh')] * model.pbar[l,'h_return'] == (param.rho/2) *\
                    (lam[l]/diam_dh[l]*edge_len[l]*1000+param.zeta) * model.v[(l,'h_return')]**2 -\
                    model.epar[(l,'dh')] * param.rho*param.g*(height[edge_all[l][1]]-height[edge_all[l][0]]) # 1000: km to m

        model.pressure_loss_r = pyo.Constraint(model.edge, rule = pressure_loss_r)

    else:

        #fix pressure
        for b in model.demvertex['dh'].union(model.intvertex['dh']):
            model.p[(b,'h_supply')].fix(param.p_inj)
            model.p[(b,'h_return')].fix(param.p_ret)


    # thermal power flow on edge
    def thm_pw(model,l,d,f):
        return model.P_dh[(l,d,f)] == param.WtoMW*param.c_p*param.rho*A_dh[l]*model.v[(l,d)]*(model.T[(l,d,f)]-param.T_ret)

    model.thm_pw = pyo.Constraint(model.edge, model.direction_dh, model.flow, rule = thm_pw)

    if pr_model_dh:

        # power loss on pipes
        # (on RHS: mean temperature is used! If tree-structure, this can be replaced by incoming (higher) temperature)
        def temp_loss_supply(model,l):
            return model.P_dh[(l,'h_supply','f_in')] - model.P_dh[(l,'h_supply','f_out')] == \
                model.epar[(l,'dh')]*u_dh[l]*edge_len[l] *1000 * (T_mean_s -param.T_ext) # 1000: km to m, u_dh includes param.WtoMW

        model.temp_loss_supply = pyo.Constraint(model.edge, rule = temp_loss_supply)

        def temp_loss_return(model,l):
            return model.P_dh[(l,'h_return','f_out')] - model.P_dh[(l,'h_return','f_in')] == \
                model.epar[(l,'dh')]*u_dh[l]*edge_len[l] * 1000 * (T_mean_r -param.T_ext) # 1000: km to m, u_dh includes param.WtoMW

        model.temp_loss_return = pyo.Constraint(model.edge, rule = temp_loss_return)

    else:

        #fix temperature
        for (l,d,f) in product(model.edge, model.direction_dh, model.flow):
            if (edge_all[l][0] in model.injvertex['dh']) and d == 'h_supply' and f == 'f_in' :
                model.T[(l,d,f)].fix(param.T_max)
            elif (edge_all[l][1] in model.demvertex['dh']) and d == 'h_return' and f == 'f_out':
                model.T[(l,d,f)].fix(param.T_ret)
            else:
                if d == 'h_supply':
                    model.T[(l,d,f)].fix(T_mean_s)
                else:
                    model.T[(l,d,f)].fix(T_mean_r)

    # balance equations

    # interior vertices

    # mass conservation
    def balance_int_mass_dh(model,b,d):
        return sum(param.rho*A_dh[l]*model.v[(l,d)] for l in [l for l, (v_from, v_to) in edge_all.items() if b == v_to]) ==\
            sum(param.rho*A_dh[l]*model.v[(l,d)] for l in [l for l, (v_from, v_to) in edge_all.items() if b == v_from])

    model.balance_int_mass_dh = pyo.Constraint(model.intvertex['dh'], model.direction_dh,rule = balance_int_mass_dh)

    # power conservation
    def balance_int_pw_dh(model,b,d):
        return sum(model.P_dh[(l,d,'f_out')] for l in [l for l, (v_from, v_to) in edge_all.items() if b == v_to]) ==\
            sum(model.P_dh[(l,d,'f_in')] for l in [l for l, (v_from, v_to) in edge_all.items() if b == v_from])

    model.balance_int_pw_dh = pyo.Constraint(model.intvertex['dh'], model.direction_dh,rule = balance_int_pw_dh)

    # same temperature for all outgoing supply pipes (works only for tree structure)
    def const_out_temp(model,l1,l2):
        return model.T[(l1,'h_supply','f_in')] == model.T[(l2,'h_supply','f_in')]

    temp_eq_out = find_same_start(edge_all)

    model.const_out_temp = pyo.Constraint(temp_eq_out, rule = const_out_temp)

    # demand vertices

    # demanded power
    def balance_dem_dh(model,b):
        ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_to]
        if len(ls) > 1:
            raise Exception("Demand vertex",b," is not a boundary vertex" )
        else:
            l = ls[0]
        return model.cload[(b,'dh')] == model.P_dh[(l,'h_supply','f_out')]

    model.balance_dem_dh = pyo.Constraint(model.demvertex['dh'],rule = balance_dem_dh)

    # continuity of velocity at demand vertices
    def contv_dem_dh(model,b):
        ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_to]
        if len(ls) > 1:
            raise Exception("Demand vertex",b," is not a boundary vertex" )
        else:
            l = ls[0]
        return model.v[(l,'h_supply')] == model.v[(l,'h_return')]

    model.contv_dem_dh = pyo.Constraint(model.demvertex['dh'],rule = contv_dem_dh)

    # continuity of temperature at demand vertices
    for b in model.demvertex['dh']:
        ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_to]
        if len(ls) > 1:
            raise Exception("Demand vertex",b," is not a boundary vertex" )
        elif len(ls) != 0:
            l = ls[0]
            model.T[l,'h_return','f_out'].fix(param.T_ret)

    # injection vertices

    # fix outgoing temperature and ingoing and outgoing pressure
    for b in model.injvertex['dh']:
        #fix temperature
        ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_from]
        l = ls[0]
        model.T[l,'h_supply','f_in'].fix(param.T_max)
        #fix pressure
        model.p[(b,'h_supply')].fix(param.p_inj)
        model.p[(b,'h_return')].fix(param.p_ret)

    # power for pressure
    def power_p_dh(model,b):
        ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_from]
        l = ls[0]
        return model.injload_p[b] == param.WtoMW*A_dh[l]*model.v[(l,'h_supply')]*param.bar_to_Pa*(model.p[(b,'h_supply')]-model.p[(b,'h_return')])

    model.power_p_dh = pyo.Constraint(model.injvertex['dh'],rule = power_p_dh)

    # power for temperature
    def power_T_dh(model,b):
        ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_from]
        l = ls[0]
        return model.injload_T[b] == param.WtoMW*param.c_p*param.rho*A_dh[l]*model.v[(l,'h_supply')]*(model.T[(l,'h_supply','f_in')]-model.T[(l,'h_return','f_in')])

    model.power_T_dh = pyo.Constraint(model.injvertex['dh'],rule = power_T_dh)

    # bounds for power for temperature at injection
    for b in model.injvertex['dh']:
        ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_from]
        l = ls[0]
        model.injload_T[b].setub(param.WtoMW*param.c_p*param.rho*A_dh[l]*v_max[l]*(param.T_max-0))

    # total power at injection vertex
    def totalload_inj_dh(model,b):
        return model.injload[(b,'dh')] == model.injload_p[b] + model.injload_T[b]

    model.totalload_inj_dh = pyo.Constraint(model.injvertex['dh'],rule = totalload_inj_dh)


    ############################# Costs ###########################################

    # costs for elec
    def costs_elec(model):
         return  model.costs['elec'] == param.costs.elec * sum(model.cconspt[(b,'elec')] for b in model.demvertex['elec'])

    model.costs_elec = pyo.Constraint(rule=costs_elec)

    # costs for heat
    def costs_heat(model):
         return model.costs['heat'] == param.costs.heat * sum(model.cconspt[(b,'dh')] for b in model.demvertex['dh'])

    model.costs_heat = pyo.Constraint(rule=costs_heat)

    # costs for transformer upgrades at electric feed-in nodes
    def costs_trafo(model):
        return model.costs['trafo'] == beta_ann['trafo'] * param.costs.trafo * sum(model.injload[(b, 'elec')] for b in model.injvertex['elec'])

    model.costs_trafo = pyo.Constraint(rule=costs_trafo)

    # costs for pump installation at district heating feed-in nodes
    def costs_pump(model):
        return model.costs['pump'] == beta_ann['pump'] * param.costs.pump * sum(model.injload[(b, 'dh')] for b in model.injvertex['dh'])

    model.costs_pump = pyo.Constraint(rule=costs_pump)

    # costs for heat pump installation
    if hp_cost_mode == 'linear':
        # load-based: HP cost decreases with renovation investment (bilinear x_retro * t, consistent with rload * t)
        if pw_retrofit:
            def costs_hp(model):
                return model.costs['hp'] == sum(
                    beta_ann['hp'] * (hp_slope_phi.get(b, 0) * (model.x_retro1[b] + model.x_retro2[b]) + hp_intercept_phi.get(b, 0)) * model.t[(b, 'hp')]
                    for b in model.demvertex_all)
        else:
            def costs_hp(model):
                return model.costs['hp'] == sum(
                    beta_ann['hp'] * (hp_slope_phi.get(b, 0) * model.x_retro[b] + hp_intercept_phi.get(b, 0)) * model.t[(b, 'hp')]
                    for b in model.demvertex_all)
    else:
        # fix mode (default): area-based HP cost, constant per cluster
        def costs_hp(model):
            return model.costs['hp'] == sum(
                beta_ann['hp'] * hp_fix_cost_total.get(b, 0) * model.t[(b, 'hp')]
                for b in model.demvertex_all)

    model.costs_hp = pyo.Constraint(rule=costs_hp)

    # costs for district heating connection at demand nodes
    def costs_dh(model):
        return model.costs['dh'] == sum(
            beta_ann['dh'] * dh_cost_total.get(b, 0) * model.t[(b, 'dh')]
            for b in model.demvertex_all)

    model.costs_dh = pyo.Constraint(rule=costs_dh)

    # costs for electric cables
    def costs_cable(model):
        return model.costs['cable'] == beta_ann['cable'] * (
            param.costs.cable * sum(edge_len[l] * (model.epar[(l, 'elec')] - epar_elec_0[l]) for l in model.edge if edge_all[l][1] not in model.demvertex_all)
            + param.costs.cable_hc * sum(edge_len[l] * (model.epar[(l, 'elec')] - epar_elec_0[l]) for l in model.edge if edge_all[l][1] in model.demvertex_all))

    model.costs_cable = pyo.Constraint(rule=costs_cable)

    # costs for district heating pipes
    def costs_pipe(model):
        return model.costs['pipe'] == beta_ann['pipe'] * (
            param.costs.pipe * sum(edge_len[l] * model.epar[(l, 'dh')] for l in model.edge if edge_all[l][1] not in model.demvertex_all)
            + param.costs.pipe_hc * sum(edge_len[l] * model.epar[(l, 'dh')] for l in model.edge if edge_all[l][1] in model.demvertex_all))

    model.costs_pipe = pyo.Constraint(rule=costs_pipe)

    # annualized retrofit investment costs (x_retro is normalized [0,1], multiply back by x_retro_max to get M€)
    if pw_retrofit:
        def costs_retrofit(model):
            return model.costs['retrofit'] == beta_ann['retrofit'] * sum(
                (model.x_retro1[b] + model.x_retro2[b]) * x_retro_max[b] for b in model.demvertex_all)
    else:
        def costs_retrofit(model):
            return model.costs['retrofit'] == beta_ann['retrofit'] * sum(
                model.x_retro[b] * x_retro_max[b] for b in model.demvertex_all)

    model.costs_retrofit = pyo.Constraint(rule=costs_retrofit)

    # annualized fixed renovation costs, proportional to normalized renovation progress x_retro in [0, 1]
    if pw_retrofit:
        def costs_retrofit_fix(model):
            return model.costs['retrofit_fix'] == beta_ann['retrofit'] * sum(
                fix_cost_total[b] * (model.x_retro1[b] + model.x_retro2[b])
                for b in model.demvertex_all
                if x_retro_max[b] > 0
            )
    else:
        def costs_retrofit_fix(model):
            return model.costs['retrofit_fix'] == beta_ann['retrofit'] * sum(
                fix_cost_total[b] * model.x_retro[b]
                for b in model.demvertex_all
                if x_retro_max[b] > 0
            )

    model.costs_retrofit_fix = pyo.Constraint(rule=costs_retrofit_fix)

    # total costs
    def costs_total(model):
        return model.costs['total'] == sum(model.costs[c] for c in model.costs_set if c != 'total') 
                            
    model.costs_total = pyo.Constraint(rule=costs_total)
    
    def objective(model):
        return model.costs['total']
                            
    model.objective = pyo.Objective(rule=objective,sense = pyo.minimize)

    if DEBUG_PRINT_MODEL:
        _debug_dir = os.path.join(os.path.dirname(__file__), 'debug')
        os.makedirs(_debug_dir, exist_ok=True)
        with open(os.path.join(_debug_dir, 'model_debug.txt'), 'w') as _f:
            model.pprint(ostream=_f)

    return model
    
    

###############################################################################
############################ solver ###########################################
###############################################################################


def solve_model(model: ConcreteModel, solver: str = 'scip') -> ConcreteModel:
    # solver

    solver = SolverFactory(solver)
    solver.solve(model, tee=True)

    if DEBUG_PRINT_MODEL:
        _debug_dir = os.path.join(os.path.dirname(__file__), 'debug')
        os.makedirs(_debug_dir, exist_ok=True)
        with open(os.path.join(_debug_dir, 'solution_debug.txt'), 'w') as _f:
            model.display(ostream=_f)

    return model


###############################################################################
####################### export solution #######################################
###############################################################################

def set_nested_dict(d: dict, keys: list[str], value: float):
    for key in keys[:-1]:
            if key not in d.keys():
                d[key] = {}
            d = d[key]
    d[keys[-1]] = value

def flatten_one_level(lst: list) -> list:
    flat = []
    for item in lst:
        if isinstance(item, (list, tuple)):
            flat.extend(item)
        else:
            flat.append(item)
    return flat

def store_model(model: ConcreteModel, annualized_costs: list[str],
                annuity_factors: dict[str, float], identifier: int = 0, name: str | None = None) -> OutputNetwork:

    data_vertices = {n: {"id": n} for n in model.vertex}
    data_edges = {l: {"id": l} for l in model.edge}
    data_costs = {}

    for v in model.component_objects(pyo.Var):
        index_set = [s.name for s in v.index_set().subsets()]
        if any('costs' in n for n in index_set):
            for k in v.keys():
                if k in annualized_costs:
                    data_costs[k] = model.costs[k].value / annuity_factors[k]
                else:
                    data_costs[k] = model.costs[k].value
        elif any('edge' in n for n in index_set):
            for k in v.keys():
                if isinstance(k,int):
                    if not isinstance(data_edges[k], dict):
                        data_edges[k] = {}
                    data_edges[k][v.name] = v[k].value
                else:
                    keys = flatten_one_level([k[0],v.name,k[1:]])
                    set_nested_dict(data_edges, keys, v[k].value)

        elif any('vertex' in n for n in index_set):
            for k in v.keys():
                if isinstance(k,int):
                    if not isinstance(data_vertices[k], dict):
                        data_vertices[k] = {}
                    data_vertices[k][v.name] = v[k].value
                else:
                    keys = flatten_one_level([k[0], v.name, k[1:]])
                    set_nested_dict(data_vertices, keys, v[k].value)

    net_sol = OutputNetwork(
        id= identifier,
        name= name,
        costs= OutputCosts(**data_costs),
        vertices=[OutputNetworkVertex(**v) for v in data_vertices.values()],
        edges= [OutputNetworkEdge(**l) for l in data_edges.values()],
    )

    return net_sol
