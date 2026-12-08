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
from pyomo.opt import SolverFactory, TerminationCondition
from itertools import product, chain
from collections import defaultdict


from app.config.base_paths import DEBUG_MODEL_EXPORT_PATH
from app.config.debug_flags import DEBUG_PRINT_MODEL
from app.data_models.input_grid_model import InputGridNetwork, NetworkParams, InputUserNetwork
from app.opt_solver.network_math_model.analytic_funcs_model import * # pyomo.environ is imported here and needed!
from app.constants.network_defaults import DN_ALL, DN_CANDIDATES, FULL_LOAD_HOURS_HEAT
from app.helper.network_helper import service_connection_eur, compute_x_retro_existing, annuity

from app.data_models.output_models import OutputNetwork, OutputCosts, OutputNetworkVertex, OutputNetworkEdge, EnergyCarrierType, SolverInfeasibleError

######################### aux functions ######################################


def dn_capacity(dn_name: str) -> float:
    """Volumetric flow a single pipe of this DN class carries at its rated velocity [m³/s]."""
    d = DN_ALL[dn_name]
    return np.pi * (d["diameter_m"] / 2) ** 2 * d["maxv_m_per_s"]


def set_edge_dn(model: ConcreteModel, l: int, dn_name: str, param: NetworkParams,
                flow_dn: str | None = None) -> None:
    """Write the pipe properties of one DN class into the mutable params of edge l.

    flow_dn overrides the DN sizing q_max_dh only — used while the flow is not yet known
    and the bound must stay permissive.
    """
    d = DN_ALL[dn_name]
    diam = d["diameter_m"]
    Re = d["maxv_m_per_s"] * diam / param.nu_dh
    lam = 0.25 / np.log10(15 / Re + d["roughness_mm"] / (diam * 3.715 * 1000)) ** 2

    # artificial plant link: lossless, otherwise temp_loss forces T_mean = T_ext when q = 0
    u_dh = 0.0 if pyo.value(model.edge_role[l]) == 'source' else param.WtoMW * d["u_w_per_mk"]

    model.A_dh[l]        = np.pi * (diam / 2) ** 2
    model.v_max_dh[l]    = d["maxv_m_per_s"]
    model.friction[l]    = lam / diam * pyo.value(model.edge_len[l]) * 1000 + param.zeta
    model.u_dh[l]        = u_dh
    model.cost_m[l]      = d["cost_eur_per_m"] * 1e-6  # M€/m
    model.q_max_dh[l]    = dn_capacity(flow_dn or dn_name)
    model.dn_selected[l] = dn_name


def select_dn_from_flow(model_new: ConcreteModel, model_old: ConcreteModel, param: NetworkParams) -> None:
    """Resize every edge of model_new to the smallest DN carrying the flow seen in model_old.

    Falls back to the largest candidate when no class covers the flow.
    """
    for l in model_new.edge:
        q_obs = max(abs(model_old.q[l, d].value or 0.0) for d in model_old.direction_dh)
        candidates = sorted(DN_CANDIDATES[pyo.value(model_new.edge_role[l])], key=dn_capacity)
        chosen = next((k for k in candidates if param.mu_dh * dn_capacity(k) >= q_obs), candidates[-1])
        set_edge_dn(model_new, l, chosen, param)


def inherit_dn(model_new: ConcreteModel, model_old: ConcreteModel, param: NetworkParams,
                permissive: bool = True) -> None:
    """Adopt the DN classes of model_old.

    permissive=True (default) keeps the loose reference flow bound — lets a later
    iteration start from the sizing Phase 3 arrived at without letting the q bound
    shape the topology.
    permissive=False uses each class's own capacity instead — for a full free-solve
    benchmark, where q must respect the pipe actually selected.
    """
    for l in model_new.edge:
        dn = pyo.value(model_old.dn_selected[l])
        if not dn:
            continue
        flow_dn = param.dn_reference[pyo.value(model_new.edge_role[l])].reference_flow if permissive else None
        set_edge_dn(model_new, l, dn, param, flow_dn=flow_dn)


def build_annuity_factors(param: NetworkParams) -> dict[str, float]:
    f_om = param.f_OM.model_dump()
    return {k: annuity(v, param.delta) + f_om[k] for k, v in param.beta.model_dump().items()}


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


def apply_user_input(model: ConcreteModel, user_input: InputUserNetwork, pw_retrofit: bool,
                     transformer_to_source: dict[int, int] | None = None,
                     edge_all: dict[int, tuple[int, int]] | None = None) -> None:
    """Apply per-cluster/provider user constraints from InputUserNetwork.
    Per-cluster specs take priority; global fields are the fallback when no cluster spec is set."""
    cluster_specs = {c.id: c for c in user_input.cluster}

    for b in model.demvertex_all:
        spec = cluster_specs.get(b)

        # cluster-level takes priority; global is fallback
        t_val = spec.t           if (spec and spec.t           is not None) else user_input.t
        x_fix = spec.x_retro_fix if (spec and spec.x_retro_fix is not None) else user_input.x_retro_fix
        x_lb  = spec.x_retro_lb  if (spec and spec.x_retro_lb  is not None) else user_input.x_retro_lb
        x_ub  = spec.x_retro_ub  if (spec and spec.x_retro_ub  is not None) else user_input.x_retro_ub

        if t_val is not None:
            for tec, val in [('hp', t_val.hp), ('dh', t_val.dh)]:
                var = model.t[(b, tec)]
                if 0.0 < val < 1.0:
                    var.domain = pyo.NonNegativeReals
                var.fix(val)

        if pw_retrofit:
            xbreak = model.x_retro1[b].ub or 0.0
            if x_fix is not None:
                model.x_retro1[b].fix(min(x_fix, xbreak))
                model.x_retro2[b].fix(max(0.0, x_fix - xbreak))
            if x_lb is not None:
                model.x_retro1[b].setlb(min(x_lb, xbreak))
                if x_lb > xbreak:
                    model.x_retro2[b].setlb(x_lb - xbreak)
            if x_ub is not None:
                if x_ub <= xbreak:
                    model.x_retro1[b].setub(x_ub)
                    model.x_retro2[b].setub(0.0)
                else:
                    model.x_retro2[b].setub(x_ub - xbreak)
        else:
            if x_fix is not None:
                model.x_retro[b].fix(x_fix)
            if x_lb is not None:
                model.x_retro[b].setlb(x_lb)
            if x_ub is not None:
                model.x_retro[b].setub(x_ub)

    # DH demand forces injection; no plant exists yet, so injload_plus > 0
    if model.find_component('b_lshp_expand') and any(
        model.t[(b, 'dh')].is_fixed() and (model.t[(b, 'dh')].value or 0) > 0 for b in model.demvertex_all
    ):
        model.b_lshp_expand.fix(1)

    # provider injection enable/disable
    if user_input.provider and transformer_to_source:
        for p in user_input.provider:
            source_id = transformer_to_source.get(p.id)
            if source_id is None:
                continue
            if not p.injection_elec and (source_id, 'elec') in model.injload:
                model.injload[(source_id, 'elec')].fix(0.0)
            if not p.injection_dh and (source_id, 'dh') in model.injload:
                model.injload[(source_id, 'dh')].fix(0.0)
                # the plant link must go too: at epar=1 pressure_sign would pin the
                # provider pressure to p_inj even though no water is injected here
                for l, (v_from, _) in (edge_all or {}).items():
                    if v_from == source_id:
                        model.epar[(l, 'dh')].fix(0)


def apply_user_input_params(
    user_input: 'InputUserNetwork | None',
    dh_connect_total: dict[int, float],
    parallel_dh: dict[int, int],
    edge_all: dict[int, tuple[int, int]],
    demvertex: dict[str, list[int]],
) -> tuple[dict[int, float], dict[int, float], dict[int, float]]:
    """Derive all parameter modifications driven by user_input before model construction.
    Returns (dh_connect_scaled, parallel_dh_scaled, x_retro_existing).
    Unmodified copies / empty dict returned when user_input is None."""
    if user_input is None:
        return dict(dh_connect_total), dict(parallel_dh), {}

    demvertex_all = {v for verts in demvertex.values() for v in verts}
    cluster_specs = {c.id: c for c in user_input.cluster}

    def t_dh_for(b: int) -> float:
        spec = cluster_specs.get(b)
        t_val = spec.t if (spec and spec.t is not None) else user_input.t
        return t_val.dh if t_val is not None else 1.0

    dh_connect_scaled = {b: v * t_dh_for(b) for b, v in dh_connect_total.items()}
    # kept fractional: int() would zero out the bundle of single-consumer clusters
    parallel_dh_scaled = {
        l: parallel_dh[l] * t_dh_for(edge_all[l][1]) if edge_all[l][1] in demvertex_all else parallel_dh[l]
        for l in parallel_dh
    }
    x_retro_existing = compute_x_retro_existing(user_input, demvertex_all)

    return dh_connect_scaled, parallel_dh_scaled, x_retro_existing


###############################################################################
############################ prepare date #####################################
###############################################################################

def build_model(net: InputGridNetwork, param: NetworkParams, pr_model_e: bool = False, pr_model_dh: bool = False, pw_retrofit: bool = False, hp_cost_mode: str = 'fix', upper_bound: float | None = None, user_input: 'InputUserNetwork | None' = None, source_to_transformer: dict[int, int] | None = None) -> ConcreteModel:

    # set parameters and new definitions
    
    # sets
    
    tec = ['hp','dh'] # technology for converting heat for the consumer
    energy = ['elec','heat'] # energy needed by consumer
    carrier = ['elec','dh'] # carrier providing energy
    flow = ['f_in', 'f_out'] # direction of flow (in, out)
    direction_dh = ['h_supply','h_return'] # direction of water in district heating networks
    costs_set = ['elec', 'heat', 'trafo', 'lshp', 'pump_op', 'cable', 'cable_hc', 'hp', 'dh_install', 'dh_connect', 'pipe', 'retrofit', 'retrofit_fix', 'total']
    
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

    # existing transformer (MW_el) / LSHP (MW_th) capacity at injection nodes; None treated as 0
    injload_elec_0 = {v.id: v.trafo_mw_0 or 0.0 for v in net.vertices if v.injection_elec}
    injload_dh_0   = {v.id: v.lshp_mw_0  or 0.0 for v in net.vertices if v.injection_dh}

    # no electric cables allowed on edge
    no_elec = {l.id: True for l in net.edges if l.no_elec == True}

    # parameters for district heating

    # mean temperature in pipes (linear simplification, cf. physical_foundations.tex)
    # param.T_mean_s/r override this when set (e.g. inherited from a prior Phase 3 solve)
    gamma = (param.T_max - param.T_ext) / (param.T_max + param.T_ret - 2*param.T_ext)
    _T_span = param.pow_fac_dh*(param.T_max - param.T_ret) + 2*(param.T_ret - param.T_ext)
    T_mean_s = param.T_mean_s if param.T_mean_s is not None else gamma * _T_span + param.T_ext
    T_mean_r = param.T_mean_r if param.T_mean_r is not None else (1-gamma) * _T_span + param.T_ext

    # number of parallel pipes per edge (topology, not from catalog)
    parallel_dh = {l.id: l.parallel_dh for l in net.edges}

    # classify edges by network role
    _injv_all = set(v for c in carrier for v in injvertex[c])
    _demv_all = set(v for c in carrier for v in demvertex[c])
    backbone_edges = {l for l in edge_all if edge_all[l][1] not in _demv_all and edge_all[l][0] not in _injv_all}
    cluster_edges  = {l for l in edge_all if edge_all[l][1] in _demv_all}
    source_edges   = {l for l in edge_all if edge_all[l][0] in _injv_all}

    role_of = {
        l: ('backbone' if l in backbone_edges else ('cluster' if l in cluster_edges else 'source'))
        for l in edge_all
    }

    # height above MSL
    height = {v.id: v.height_m_MSL for v in net.vertices}

    # no pipes allowed on edge
    no_dh = {l.id: True for l in net.edges if l.no_dh == True}

    # derived bounds for district heating variables
    pbar_max = param.p_max - param.p_min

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

    # HP cost parameters per demand node (M€)
    hp_fix_cost_total = {v.id: v.hp_fix_cost_total for v in net.vertices if v.demand_node and v.hp_fix_cost_total is not None}
    # load-based HP cost function, pre-scaled for normalized x_retro in [0, 1]
    hp_slope_phi = {v.id: v.hp_cost_fn_linear[0] * x_retro_max[v.id] for v in net.vertices if v.demand_node and v.hp_cost_fn_linear and x_retro_max.get(v.id)}
    hp_intercept_phi = {v.id: v.hp_cost_fn_linear[1] for v in net.vertices if v.demand_node and v.hp_cost_fn_linear}

    # DH cost parameters per demand node (M€)
    dh_fix_cost_total = {v.id: v.dh_fix_cost_total for v in net.vertices if v.demand_node and v.dh_fix_cost_total is not None}
    # load-based DH cost function, pre-scaled for normalized x_retro in [0, 1]
    dh_slope_phi = {v.id: v.dh_cost_fn_linear[0] * x_retro_max[v.id] for v in net.vertices if v.demand_node and v.dh_cost_fn_linear and x_retro_max.get(v.id)}
    dh_intercept_phi = {v.id: v.dh_cost_fn_linear[1] for v in net.vertices if v.demand_node and v.dh_cost_fn_linear}
    # house connection costs: n_buildings * service connection price of the cluster DN (M€)
    _service_conn = service_connection_eur(param) * 1e-6
    dh_connect_total = {v.id: (v.buildings_per_cluster or v.consumers_per_cluster) * _service_conn
                        for v in net.vertices if v.demand_node}

    # annuity factors per investment type
    beta_ann = build_annuity_factors(param)
    
    # t_dh shrinks the house-connection bundle — hydraulics and costs must agree
    dh_connect_scaled, parallel_dh, x_retro_existing = apply_user_input_params(
        user_input, dh_connect_total, parallel_dh, edge_all, demvertex,
    )

    # lshp big-M: losses capped at 2*(1-pow_fac_dh) of demand (≈20% at pow_fac=0.9)
    heat_max = sum((retrofit_intercept_pw_hload if pw_retrofit else retrofit_intercept_hload).values())
    thermal_max = heat_max * (1 + 2 * (1 - param.pow_fac_dh))
    # linear model injects at T_max against a fixed return temperature
    inj_ratio = (param.T_max - T_mean_r) / (T_mean_s - param.T_ret)
    M_lshp = inj_ratio * thermal_max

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


    ###################### initialize parameters ##################################

    model.edge_len  = pyo.Param(model.edge, initialize=edge_len)  # km
    model.edge_role = pyo.Param(model.edge, within=pyo.Any, initialize=role_of)

    # properties of the DN class currently assigned to an edge; mutable so that
    # _fix_structural_vars can resize an edge once its flow is known
    model.A_dh        = pyo.Param(model.edge, mutable=True, initialize=0.0)
    model.q_max_dh    = pyo.Param(model.edge, mutable=True, initialize=0.0)
    model.v_max_dh    = pyo.Param(model.edge, mutable=True, initialize=0.0)
    model.friction    = pyo.Param(model.edge, mutable=True, initialize=0.0)
    model.u_dh        = pyo.Param(model.edge, mutable=True, initialize=0.0)
    model.cost_m      = pyo.Param(model.edge, mutable=True, initialize=0.0)
    model.dn_selected = pyo.Param(model.edge, mutable=True, within=pyo.Any, initialize='')

    for l in model.edge:
        ref = param.dn_reference[role_of[l]]
        set_edge_dn(model, l, ref.reference, param, flow_dn=ref.reference_flow)

    # thermal capacity of an edge at its current DN — expression, so resizing carries through
    def P_dh_max(m, l, d):
        dT = param.T_max - param.T_ret if d == 'h_supply' else param.T_ret - param.T_ext
        return param.WtoMW * param.c_p * param.rho * param.mu_dh * m.q_max_dh[l] * parallel_dh[l] * dT


    ###################### initialize variables ###################################

    # technology
    model.t = pyo.Var(model.demvertex_all,model.tec, domain=pyo.Binary)
    if param.costs.lshp_fix > 0:
        model.b_lshp_expand = pyo.Var(domain=pyo.Binary)  # 1 if any LSHP capacity is added

    # demand

    # load after renovation and installing battaries
    # (battaries useful to decrease load?)
    model.rload = pyo.Var(model.demvertex_all, model.energy, domain=pyo.NonNegativeReals)
    model.cload = pyo.Var(model.demvertex_all, model.carrier, domain=pyo.NonNegativeReals)
    model.injload      = pyo.Var(model.injvertex_all, model.carrier, domain=pyo.NonNegativeReals)
    model.injload_plus = pyo.Var(model.injvertex_all, model.carrier, domain=pyo.NonNegativeReals)

    # consumption after renovation and installing solar panels/battaries
    model.rconspt = pyo.Var(model.demvertex_all,model.energy, domain=pyo.NonNegativeReals)
    model.cconspt = pyo.Var(model.demvertex_all,model.carrier, domain=pyo.NonNegativeReals)
    model.injconspt = pyo.Var(model.carrier, domain=pyo.NonNegativeReals)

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

    # voltage at vertex in kV (u_min/u_max params are in V → divide by 1000 for kV)
    if pr_model_e:
        model.U = pyo.Var(model.vertex, bounds=(param.u_min/1000, param.u_max/1000), domain=pyo.NonNegativeReals)
    else:
        # squared voltage (LinDistFlow-style state variable) — carries the linear branch
        model.U_sq = pyo.Var(model.vertex,
                              bounds=((param.u_min/1000)**2, (param.u_max/1000)**2),
                              domain=pyo.NonNegativeReals)

    # variables for district heating

    # pressure
    model.p = pyo.Var(model.vertex,model.direction_dh, bounds = (param.p_min,param.p_max), domain=pyo.Reals)

    # power flow: bounded by maximum thermal power per pipe
    model.P_dh = pyo.Var(model.edge, model.direction_dh, model.flow,
                          bounds=lambda m, l, d, f: (-pyo.value(P_dh_max(m, l, d)), pyo.value(P_dh_max(m, l, d))),
                          domain=pyo.Reals)

    # pressure difference: bounded by [-(p_max-p_min), p_max-p_min] since pbar = p_i - p_j
    model.pbar = pyo.Var(model.edge, model.direction_dh, bounds=(-pbar_max, pbar_max), domain=pyo.Reals)

    # temperature (node-based): supply in [T_ret, T_max], return in [T_ext, T_ret]
    model.T = pyo.Var(model.vertex, model.direction_dh,
                      bounds=lambda m, v, d: (param.T_ret, param.T_max) if d == 'h_supply' else (param.T_ext, param.T_max),
                      domain=pyo.NonNegativeReals)

    # temperature at the pipe ends: f_in sits at edge_all[l][0], f_out at edge_all[l][1].
    # Which end is the inlet follows from b_pos/b_neg, so the index stays geometric.
    model.T_e = pyo.Var(model.edge, model.direction_dh, model.flow,
                        bounds=lambda m, l, d, f: (param.T_ret, param.T_max) if d == 'h_supply' else (param.T_ext, param.T_max),
                        domain=pyo.NonNegativeReals)

    # volumetric flow q = A_total * v [m³/s]; primary DH flow variable for all phases
    model.q = pyo.Var(model.edge, model.direction_dh, domain=pyo.Reals)

    # velocity and O3 reformulation variables — only for MIQCP hydraulics (Phase 2/3)
    if pr_model_dh:
        model.v = pyo.Var(model.edge, model.direction_dh, domain=pyo.Reals)
        model.v_abs = pyo.Var(model.edge, model.direction_dh, domain=pyo.NonNegativeReals)   # |v| ≥ 0
        model.pbar_abs = pyo.Var(model.edge, model.direction_dh, domain=pyo.NonNegativeReals) # |pbar_friction| ≥ 0
        model.b_pos = pyo.Var(model.edge, model.direction_dh, domain=pyo.Binary)
        model.b_neg = pyo.Var(model.edge, model.direction_dh, domain=pyo.Binary)

    # loads for pressure and temperature at inj vertex
    model.injload_p = pyo.Var(model.injvertex['dh'],domain=pyo.NonNegativeReals)
    model.injload_T = pyo.Var(model.injvertex['dh'],bounds = (0,param.T_max),domain=pyo.NonNegativeReals)

    ########################## fix values for debug ################################

    # for b in model.demvertex_all:
    #     ub = x_retro_max.get(b)
    #     if ub is not None and ub > 0:
    #         model.x_retro[b].fix(ub)

    # if pr_model_dh:
    #     for l in model.edge:
    #         model.b_neg[(l, 'h_supply')].fix(0)
    #         model.b_pos[(l, 'h_return')].fix(0)

    # for l in model.edge:
    #     model.epar[(l, 'dh')].fix(1)

    # if pr_model_dh:
    #     for l in model.edge:
    #         model.epar[(l, 'dh')].fix(1)
    #     # Fix flow direction for edges where DH supply goes against edge orientation (j→i)
    #     # Chain A32 ← KV/VA1 ← KV/VA9: supply backward on edges 6 and 15
    #     for l in [6, 15]:
    #         model.b_pos[(l, 'h_supply')].fix(0)
    #         model.b_neg[(l, 'h_supply')].fix(1)
    #         model.b_pos[(l, 'h_return')].fix(1)
    #         model.b_neg[(l, 'h_return')].fix(0)

    # Degeneracy check (hp/base): x_retro2 sat strictly interior for these clusters.
    # Run once per value of the flag and compare the objective.
    # FIX_X_RETRO2_AT_UB = True
    # for b in [10610, 10625, 10626, 10634]:
    #     model.x_retro2[b].fix(model.x_retro2[b].ub if FIX_X_RETRO2_AT_UB else 0.0)

    ########################## fix values from data ################################

    # forbidden edges: fix epar and power to 0 (no ohmic law applied, see edge sets below)
    for l in no_elec:
        model.epar[l,'elec'].fix(0)
        for f in model.flow:
            model.P_e[(l, f)].fix(0)

    for l in no_dh:
        model.epar[l, 'dh'].fix(0)

    # edge_len[12] = 0

    ###################### fix values from user input #############################

    if user_input is not None:
        transformer_to_source = {v: k for k, v in source_to_transformer.items()} if source_to_transformer else None
        apply_user_input(model, user_input, pw_retrofit, transformer_to_source, edge_all)

    ########################## define constraints #################################

    # technology

    def tec_rule(model,b):
        return sum(model.t[(b,t)] for t in tec) == 1

    model.tec_rule = pyo.Constraint(model.demvertex_all,rule = tec_rule)


    #################### loads and consumption ####################################

    # electricity load/conspt is constant (unaffected by renovation) — fix directly
    for b in model.demvertex_all:
        model.rload[(b, 'elec')].fix(load['elec'][b])
        model.rconspt[(b, 'elec')].fix(conspt['elec'][b])

    # energy loads after renovation (heat only — elec fixed above)
    if pw_retrofit:
        def rload_def(model, b, e):
            if e == 'elec':
                return pyo.Constraint.Skip
            return model.rload[(b, e)] == (retrofit_slope1_hload[b] * model.x_retro1[b]
                                           + retrofit_slope2_hload[b] * model.x_retro2[b]
                                           + retrofit_intercept_pw_hload[b])
    else:
        def rload_def(model, b, e):
            if e == 'elec':
                return pyo.Constraint.Skip
            return model.rload[(b, e)] == retrofit_slope_hload[b] * model.x_retro[b] + retrofit_intercept_hload[b]

    model.rload_def = pyo.Constraint(model.demvertex_all, model.energy, rule=rload_def)

    # energy consumption after renovation (heat only — elec fixed above)
    if pw_retrofit:
        def rconspt_def(model, b, e):
            if e == 'elec':
                return pyo.Constraint.Skip
            return model.rconspt[(b, e)] == (retrofit_slope1_hconspt[b] * model.x_retro1[b]
                                             + retrofit_slope2_hconspt[b] * model.x_retro2[b]
                                             + retrofit_intercept_pw_hconspt[b])
    else:
        def rconspt_def(model, b, e):
            if e == 'elec':
                return pyo.Constraint.Skip
            return model.rconspt[(b, e)] == retrofit_slope_hconspt[b] * model.x_retro[b] + retrofit_intercept_hconspt[b]

    model.rconspt_def = pyo.Constraint(model.demvertex_all, model.energy, rule=rconspt_def)

    # upper bounds for heat load/conspt = intercept (value at x_retro=0, slopes are negative)
    for b in model.demvertex_all:
        if pw_retrofit:
            model.rload[(b, 'heat')].setub(retrofit_intercept_pw_hload[b])
            model.rconspt[(b, 'heat')].setub(retrofit_intercept_pw_hconspt[b])
        else:
            model.rload[(b, 'heat')].setub(retrofit_intercept_hload[b])
            model.rconspt[(b, 'heat')].setub(retrofit_intercept_hconspt[b])

    # loads by carrier
    def cload_def(model,b,s):
        if s == 'elec':
            return model.cload[(b,s)] == model.rload[(b,'elec')] +\
                                (model.rload[(b,'heat')]*model.t[(b,'hp')]) * param.cop**(-1)
        if s == 'dh':
            return model.cload[(b,s)] == model.rload[(b,'heat')]*model.t[(b,'dh')]

    model.cload_def = pyo.Constraint(model.demvertex_all,model.carrier, rule = cload_def)

    # consumption by carrier
    def cconspt_def(model,b,s):
        if s == 'elec':
            return model.cconspt[(b,s)] == model.rconspt[(b,'elec')] +\
                                (model.rconspt[(b,'heat')]*model.t[(b,'hp')]) * param.cop**(-1)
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

    # total injected energy (dh: + distribution heat losses via power factor)

    def sum_cconspt_e(model):
        return model.injconspt['elec'] == \
            sum(model.cconspt[(b,'elec')] for b in model.demvertex['elec'])

    model.sum_cconspt_e = pyo.Constraint(rule=sum_cconspt_e)

    def sum_cconspt_dh(model):
        return model.injconspt['dh'] == \
            param.pow_fac_dh**(-1) * sum(model.cconspt[(b,'dh')] for b in model.demvertex['dh'])

    model.sum_cconspt_dh = pyo.Constraint(rule=sum_cconspt_dh)


    ########################### electricity ######################################

    # Phase 2 (pr_model_dh=True): allow transformer tap regulation [u_min_inj, u_max]
    # Phase 1 / 1.5: fix at u_max — keeps McCormick bounds tight and NLP fast
    for b in model.injvertex['elec']:
        # if pr_model_e:
        #     model.U[b].setlb(param.u_min_inj / 1000)
        #     model.U[b].setub(param.u_max / 1000)
        # else:
        if pr_model_e:
            model.U[b].fix(param.u_max / 1000)
        else:
            model.U_sq[b].fix((param.u_max / 1000) ** 2)

    # maximal power per line

    for (l,f) in product(model.edge,model.flow):
        model.P_e[(l,f)].setub(max_power[l]*param.mu_e)
        model.P_e[(l,f)].setlb(-max_power[l]*param.mu_e)

    # fix power flow direction at injection/demand boundary nodes:
    #   injection nodes are always v_from → P_e >= 0 on outgoing edges
    #   demand nodes are always v_to → P_e >= 0 on incoming edges
    # providers sit on an R=0 source edge (voltage_eq_r0), so they are pinned to the
    # same potential as their injection node — extend the same rule to their edges,
    # in whichever direction the provider happens to be recorded (from or to).
    # Only needed in Phase 1 (pr_model_e=False): without Ohm's law, Phase 1 has no
    # other way to know this; Phase 2/3 enforce it automatically via ohmic_law, so
    # the extra bound there is redundant and only costs extra solver iterations.
    inj_elec = set(model.injvertex['elec'])
    dem_elec = set(model.demvertex['elec'])
    #provider_elec = set(source_to_transformer.values()) if source_to_transformer and not pr_model_e else set()
    provider_elec = set() # this is the recommended setting! If runtimes too long, then use time limit.
    for l in model.edge:
        from_v, to_v = edge_all[l][0], edge_all[l][1]
        if from_v in inj_elec or to_v in dem_elec or from_v in provider_elec:
            for f in model.flow:
                model.P_e[(l, f)].setlb(0)
        elif to_v in provider_elec:
            for f in model.flow:
                model.P_e[(l, f)].setub(0)

    # lower bound = max(1, existing cables); upper bound = lb + par_max_e
    for l in [l for l in edge_all if l not in no_elec]:
        lb = max(1, epar_elec_0[l])
        model.epar[l, 'elec'].setlb(lb)
        model.epar[l, 'elec'].setub(lb + param.par_max_e)

    if pr_model_e:

        edge_r_nonzero = [l for l in edge_all if res_e[l] != 0 and l not in no_elec]
        edge_r_zero    = [l for l in edge_all if res_e[l] == 0 and l not in no_elec]

        # power resistance relation on edges with R ≠ 0
        def ohmic_law_in(model, l):
            return res_e[l]*edge_len[l]*model.P_e[(l,'f_in')] == model.U[edge_all[l][0]] *\
                (model.U[edge_all[l][0]]-model.U[edge_all[l][1]])

        model.ohmic_law_in = pyo.Constraint(edge_r_nonzero, rule=ohmic_law_in)

        def ohmic_law_out(model, l):
            return res_e[l]*edge_len[l]*model.P_e[(l,'f_out')] == model.U[edge_all[l][1]] *\
                (model.U[edge_all[l][0]]-model.U[edge_all[l][1]])

        model.ohmic_law_out = pyo.Constraint(edge_r_nonzero, rule=ohmic_law_out)

        # R = 0 edges (artificial injection edges): no power loss, equal voltages
        def no_loss_r0(model, l):
            return model.P_e[(l, 'f_in')] == model.P_e[(l, 'f_out')]

        model.no_loss_r0 = pyo.Constraint(edge_r_zero, rule=no_loss_r0)

        def voltage_eq_r0(model, l):
            return model.U[edge_all[l][0]] == model.U[edge_all[l][1]]

        model.voltage_eq_r0 = pyo.Constraint(edge_r_zero, rule=voltage_eq_r0)

    else:
        # DC power-flow approximation (LinDistFlow): drop the quadratic loss term in
        # U_sq_from - U_sq_to = 2*R*P (exact identity U_sq = U^2, loss term R^2*P^2/U_from^2
        # dropped). Gives P_e a real, resistance-weighted direction/split instead of being
        # fully free — no dependency on a global nominal voltage (see Schritt 12 in the plan).
        def ohmic_law_lin(model, l):
            return model.U_sq[edge_all[l][0]] - model.U_sq[edge_all[l][1]] == \
                2 * res_e[l] * edge_len[l] * model.P_e[(l, 'f_out')]
        model.ohmic_law_lin = pyo.Constraint(
            [l for l in edge_all if l not in no_elec], rule=ohmic_law_lin)

        # DC approximation drops the quadratic loss term: lossless, like the exact model
        # would be with R=0.
        def no_loss_lin(model, l):
            return model.P_e[(l, 'f_in')] == model.P_e[(l, 'f_out')]
        model.no_loss_lin = pyo.Constraint(model.edge, rule=no_loss_lin)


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

    # pow_fac_e accounts for reactive-power losses (Ohm's law only models active power),
    # so it applies regardless of pr_model_e.
    def balance_inj_e(model, b):
        ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_from]
        if len(ls) > 1:
            raise Exception("Injection vertex ", b, " is not a boundary vertex")
        else:
            l = ls[0]
        return model.injload[(b, 'elec')] == \
            param.pow_fac_e**(-1) * model.P_e[(l, 'f_in')] * model.epar[(l, 'elec')]

    model.balance_inj_e = pyo.Constraint(model.injvertex['elec'], rule=balance_inj_e)

    # bounds for loads at injection nodes
    for b in model.injvertex['elec']:
        ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_from]
        l = ls[0]
        lb = max(1, epar_elec_0[l])
        model.injload[(b, 'elec')].setub(max_power[l]*param.mu_e*(lb + param.par_max_e))


    ########################### district heating ##################################

    inj_dh = set(injvertex['dh'])
    dem_dh = set(demvertex['dh'])

    # Big-M on q: capacity of the assigned DN, zeroed when no pipe is built
    def q_bound_ub(model, l, d):
        return model.q[(l, d)] <= param.mu_dh * model.q_max_dh[l] * model.epar[(l, 'dh')]
    model.q_bound_ub = pyo.Constraint(model.edge, model.direction_dh, rule=q_bound_ub)

    def q_bound_lb(model, l, d):
        return model.q[(l, d)] >= -param.mu_dh * model.q_max_dh[l] * model.epar[(l, 'dh')]
    model.q_bound_lb = pyo.Constraint(model.edge, model.direction_dh, rule=q_bound_lb)

    # fix q direction at injection/demand nodes
    for l in model.edge:
        from_v, to_v = edge_all[l][0], edge_all[l][1]
        if from_v in inj_dh or to_v in dem_dh:
            model.q[(l, 'h_supply')].setlb(0)
            model.q[(l, 'h_return')].setub(0)
        if to_v in inj_dh or from_v in dem_dh:
            model.q[(l, 'h_supply')].setub(0)
            model.q[(l, 'h_return')].setlb(0)

    # no house connection without DH demand; fractional t still needs the pipe
    def hc_dh_link(model, l):
        b = edge_all[l][1]
        if b not in dem_dh or model.t[(b, 'dh')].is_fixed():
            return pyo.Constraint.Skip
        return model.epar[(l, 'dh')] <= model.t[(b, 'dh')]
    model.hc_dh_link = pyo.Constraint(model.edge, rule=hc_dh_link)

    for l in model.edge:
        b = edge_all[l][1]
        if b in dem_dh and model.t[(b, 'dh')].is_fixed() and model.t[(b, 'dh')].value == 0:
            model.epar[(l, 'dh')].fix(0)

    # pressure difference
    def press_diff_dh(model,l,d):
        return model.pbar[l,d] == model.p[(edge_all[l][0],d)] - model.p[(edge_all[l][1],d)]

    model.press_diff_dh = pyo.Constraint(model.edge,model.direction_dh, rule = press_diff_dh)

    # physical behavior in pipes

    if pr_model_dh:

        # b_pos + b_neg == epar: when no pipe (epar=0), both are 0 → v_abs=0 via v_abs_bound → v=0
        def b_sum(model, l, d):
            return model.b_pos[(l, d)] + model.b_neg[(l, d)] == model.epar[(l, 'dh')]
        model.b_sum = pyo.Constraint(model.edge, model.direction_dh, rule=b_sum)

        # Big-M: |v| = 0 when no pipe
        def v_abs_bound(model, l, d):
            return model.v_abs[(l, d)] <= param.mu_dh * model.v_max_dh[l] * model.epar[(l, 'dh')]
        model.v_abs_bound = pyo.Constraint(model.edge, model.direction_dh, rule=v_abs_bound)

        # convex relaxation of |pbar| = c*|v|²; excess head costs pump power, so tight
        def friction_loss(model, l, d):
            return model.pbar_abs[(l, d)] == (param.rho / 2 / param.bar_to_Pa) * model.friction[l] * model.v_abs[(l, d)] ** 2
        model.friction_loss = pyo.Constraint(model.edge, model.direction_dh, rule=friction_loss)

        # O3 — bilinear (binary × continuous): pbar = (b_pos - b_neg)*|pbar_friction| + gravity
        # expanded so each binary×continuous product is a separate term (needed for McCormick detection)
        def pressure_sign(model, l, d):
            dh = height[edge_all[l][0]] - height[edge_all[l][1]]
            return model.epar[(l, 'dh')] * model.pbar[(l, d)] == \
                model.b_pos[(l, d)] * model.pbar_abs[(l, d)] - \
                model.b_neg[(l, d)] * model.pbar_abs[(l, d)] - \
                model.epar[(l, 'dh')] * param.rho * param.g / param.bar_to_Pa * dh
        model.pressure_sign = pyo.Constraint(model.edge, model.direction_dh, rule=pressure_sign)

        # O3 — bilinear (binary × continuous): v = (b_pos - b_neg) * |v|
        # expanded so each binary×continuous product is a separate term (needed for McCormick detection)
        def velocity_sign(model, l, d):
            return model.v[(l, d)] == \
                model.b_pos[(l, d)] * model.v_abs[(l, d)] - \
                model.b_neg[(l, d)] * model.v_abs[(l, d)]
        model.velocity_sign = pyo.Constraint(model.edge, model.direction_dh, rule=velocity_sign)

        # links q and v; A_dh is a param, so this stays linear
        def q_link(model, l, d):
            return model.q[(l, d)] == model.A_dh[l] * model.v[(l, d)]
        model.q_link = pyo.Constraint(model.edge, model.direction_dh, rule=q_link)

    else:

        #fix pressure
        for b in model.demvertex['dh'].union(model.intvertex['dh']):
            model.p[(b,'h_supply')].fix(param.p_inj)
            model.p[(b,'h_return')].fix(param.p_ret)


    # Big-M: P_dh = 0 when no pipe installed — linear cut that avoids relying on nonlinear chain
    def P_dh_ub(model, l, d, f):
        return model.P_dh[(l, d, f)] <= P_dh_max(model, l, d) * model.epar[(l, 'dh')]
    model.P_dh_ub = pyo.Constraint(model.edge, model.direction_dh, model.flow, rule=P_dh_ub)

    def P_dh_lb(model, l, d, f):
        return model.P_dh[(l, d, f)] >= -P_dh_max(model, l, d) * model.epar[(l, 'dh')]
    model.P_dh_lb = pyo.Constraint(model.edge, model.direction_dh, model.flow, rule=P_dh_lb)

    # thermal power flow on edge (pipe-end temperatures)
    def thm_pw_in(model, l, d):
        return model.P_dh[(l, d, 'f_in')] == \
            param.WtoMW * param.c_p * param.rho * parallel_dh[l] * model.q[(l, d)] * \
            (model.T_e[(l, d, 'f_in')] - param.T_ret)
    model.thm_pw_in = pyo.Constraint(model.edge, model.direction_dh, rule=thm_pw_in)

    def thm_pw_out(model, l, d):
        return model.P_dh[(l, d, 'f_out')] == \
            param.WtoMW * param.c_p * param.rho * parallel_dh[l] * model.q[(l, d)] * \
            (model.T_e[(l, d, 'f_out')] - param.T_ret)
    model.thm_pw_out = pyo.Constraint(model.edge, model.direction_dh, rule=thm_pw_out)

    if pr_model_dh:

        # power loss on pipes: P_in - P_out = epar * n * U * l * ((T_in + T_out)/2 - T_ext)
        def temp_loss(model, l, d):
            T_mean = (model.T_e[(l, d, 'f_in')] + model.T_e[(l, d, 'f_out')]) / 2
            return model.P_dh[(l, d, 'f_in')] - model.P_dh[(l, d, 'f_out')] == \
                model.epar[(l, 'dh')] * parallel_dh[l] * 0.5 * model.u_dh[l] * edge_len[l] * 1000 * (T_mean - param.T_ext)
        model.temp_loss = pyo.Constraint(model.edge, model.direction_dh, rule=temp_loss)

        # inlet end carries the node temperature; b_pos/b_neg pick it, no tree assumed
        # M_return bounds the return spread; not implied by the [T_ext, T_max] bounds
        M_T = {d: (param.T_max - param.T_ret) if d == 'h_supply' else (param.T_ret - param.T_ext)
               for d in direction_dh}

        # b_pos = 1: water enters at the f_in end, which sits at node edge_all[l][0]
        def inlet_temp_pos_ub(model, l, d):
            return model.T_e[(l, d, 'f_in')] - model.T[(edge_all[l][0], d)] <= \
                M_T[d] * (1 - model.b_pos[(l, d)])
        model.inlet_temp_pos_ub = pyo.Constraint(model.edge, model.direction_dh, rule=inlet_temp_pos_ub)

        def inlet_temp_pos_lb(model, l, d):
            return model.T_e[(l, d, 'f_in')] - model.T[(edge_all[l][0], d)] >= \
                -M_T[d] * (1 - model.b_pos[(l, d)])
        model.inlet_temp_pos_lb = pyo.Constraint(model.edge, model.direction_dh, rule=inlet_temp_pos_lb)

        # b_neg = 1: water enters at the f_out end, which sits at node edge_all[l][1]
        def inlet_temp_neg_ub(model, l, d):
            return model.T_e[(l, d, 'f_out')] - model.T[(edge_all[l][1], d)] <= \
                M_T[d] * (1 - model.b_neg[(l, d)])
        model.inlet_temp_neg_ub = pyo.Constraint(model.edge, model.direction_dh, rule=inlet_temp_neg_ub)

        def inlet_temp_neg_lb(model, l, d):
            return model.T_e[(l, d, 'f_out')] - model.T[(edge_all[l][1], d)] >= \
                -M_T[d] * (1 - model.b_neg[(l, d)])
        model.inlet_temp_neg_lb = pyo.Constraint(model.edge, model.direction_dh, rule=inlet_temp_neg_lb)

    else:

        # linear simplification: the complete node temperature field is pinned here
        for b in model.injvertex['dh']:
            model.T[(b, 'h_supply')].fix(param.T_max)
            model.T[(b, 'h_return')].fix(T_mean_r)
        for b in model.intvertex['dh']:
            model.T[(b, 'h_supply')].fix(T_mean_s)
            model.T[(b, 'h_return')].fix(T_mean_r)
        for b in model.demvertex['dh']:
            model.T[(b, 'h_supply')].fix(T_mean_s)
            model.T[(b, 'h_return')].fix(param.T_ret)

        # pipe ends too, otherwise q * T_e in thm_pw turns Phase 1 into a MIQCP
        for l in model.edge:
            for f in model.flow:
                model.T_e[(l, 'h_supply', f)].fix(T_mean_s)
                model.T_e[(l, 'h_return', f)].fix(T_mean_r)

        # terminal ends keep the design values; their gap to T_mean is the network loss
        for b in model.injvertex['dh']:
            l = [l for l, (v_from, v_to) in edge_all.items() if b == v_from][0]
            model.T_e[(l, 'h_supply', 'f_in')].fix(param.T_max)
        for b in model.demvertex['dh']:
            l = [l for l, (v_from, v_to) in edge_all.items() if b == v_to][0]
            model.T_e[(l, 'h_return', 'f_out')].fix(param.T_ret)

    # balance equations

    # interior vertices

    # mass conservation
    def balance_int_mass_dh(model, b, d):
        return sum(param.rho * parallel_dh[l] * model.q[(l, d)] for l, (v_from, v_to) in edge_all.items() if b == v_to) == \
            sum(param.rho * parallel_dh[l] * model.q[(l, d)] for l, (v_from, v_to) in edge_all.items() if b == v_from)
    model.balance_int_mass_dh = pyo.Constraint(model.intvertex['dh'], model.direction_dh, rule=balance_int_mass_dh)

    # power conservation — with T_e this yields the node mixing temperature
    def balance_int_pw_dh(model,b,d):
        return sum(model.P_dh[(l,d,'f_out')] for l in [l for l, (v_from, v_to) in edge_all.items() if b == v_to]) ==\
            sum(model.P_dh[(l,d,'f_in')] for l in [l for l, (v_from, v_to) in edge_all.items() if b == v_from])

    model.balance_int_pw_dh = pyo.Constraint(model.intvertex['dh'], model.direction_dh,rule = balance_int_pw_dh)

    # demand vertices

    if pr_model_dh:
        # min differential pressure at demand node (only meaningful when pressures are variable)
        def mindeltap_dem_dh(model, b):
            ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_to]
            if not ls:
                return pyo.Constraint.Skip
            return model.p[(b, 'h_supply')] - model.p[(b, 'h_return')] >= param.delta_p_min * model.epar[(ls[0], 'dh')]
        model.mindeltap_dem_dh = pyo.Constraint(model.demvertex['dh'], rule=mindeltap_dem_dh)

    # demanded power
    def balance_dem_dh(model,b):
        ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_to]
        if len(ls) > 1:
            raise Exception("Demand vertex",b," is not a boundary vertex" )
        else:
            l = ls[0]
        return model.cload[(b,'dh')] == model.P_dh[(l,'h_supply','f_out')] + model.P_dh[(l,'h_return','f_out')]

    model.balance_dem_dh = pyo.Constraint(model.demvertex['dh'],rule = balance_dem_dh)

    # continuity of flow at demand vertices: supply and return carry equal mass in opposite directions
    def contv_dem_dh(model, b):
        ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_to]
        if len(ls) > 1:
            raise Exception("Demand vertex", b, " is not a boundary vertex")
        l = ls[0]
        return model.q[(l, 'h_supply')] == -model.q[(l, 'h_return')]
    model.contv_dem_dh = pyo.Constraint(model.demvertex['dh'], rule=contv_dem_dh)

    # fix return temperature at demand nodes and supply temperature at injection nodes
    for b in model.demvertex['dh']:
        model.T[(b, 'h_return')].setlb(param.T_ret)
        # if pr_model_dh:
        #     model.T[(b, 'h_return')].setlb(param.T_ret)
        # else:
        #     model.T[(b, 'h_return')].fix(param.T_ret)

    for b in model.injvertex['dh']:
        model.T[(b, 'h_supply')].fix(param.T_max)
        model.p[(b, 'h_supply')].fix(param.p_inj)
        if not pr_model_dh:
            model.p[(b, 'h_return')].fix(param.p_ret)

    # return temperature must not exceed supply temperature at any node
    def T_return_below_supply(model, v):
        return model.T[(v, 'h_return')] <= model.T[(v, 'h_supply')]
    model.T_return_below_supply = pyo.Constraint(model.demvertex["dh"], rule=T_return_below_supply)

    # boundary nodes are leaves with one pipe and a direction fixed by O4, so the node end
    # couples directly — no disjunction needed; balance_int_pw_dh mixes only at interior ones
    def T_boundary_dem(model, b, d):
        l = [l for l, (v_from, v_to) in edge_all.items() if b == v_to][0]
        if model.T[(b, d)].fixed and model.T_e[(l, d, 'f_out')].fixed:
            return pyo.Constraint.Skip
        return model.T[(b, d)] == model.T_e[(l, d, 'f_out')]
    model.T_boundary_dem = pyo.Constraint(model.demvertex['dh'], model.direction_dh, rule=T_boundary_dem)

    def T_boundary_inj(model, b, d):
        l = [l for l, (v_from, v_to) in edge_all.items() if b == v_from][0]
        if model.T[(b, d)].fixed and model.T_e[(l, d, 'f_in')].fixed:
            return pyo.Constraint.Skip
        return model.T[(b, d)] == model.T_e[(l, d, 'f_in')]
    model.T_boundary_inj = pyo.Constraint(model.injvertex['dh'], model.direction_dh, rule=T_boundary_inj)

    # power for pressure
    def power_p_dh(model, b):
        ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_from]
        l = ls[0]
        return model.injload_p[b] == \
            param.WtoMW * parallel_dh[l] * model.q[(l, 'h_supply')] * param.bar_to_Pa * \
            (model.p[(b, 'h_supply')] - model.p[(b, 'h_return')])
    model.power_p_dh = pyo.Constraint(model.injvertex['dh'], rule=power_p_dh)

    # power for temperature
    def power_T_dh(model,b):
        ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_from]
        l = ls[0]
        # enthalpy flux across the plant boundary; linear, unlike the v*T product
        return model.injload_T[b] == model.P_dh[(l, 'h_supply', 'f_in')] + model.P_dh[(l, 'h_return', 'f_in')]

    model.power_T_dh = pyo.Constraint(model.injvertex['dh'],rule = power_T_dh)

    # bounds for power for temperature at injection
    for b in model.injvertex['dh']:
        ls = [l for l, (v_from, v_to) in edge_all.items() if b == v_from]
        l = ls[0]
        q_max_l = param.mu_dh * pyo.value(model.q_max_dh[l])
        model.injload_T[b].setub(param.WtoMW * param.c_p * param.rho * parallel_dh[l] * q_max_l * (param.T_max - param.T_ext))

    # total electric input: heat source (thermal/cop_dh) + circulation pump (hydraulic/eta_pump)
    def totalload_inj_dh(model, b):
        return model.injload[(b, 'dh')] == model.injload_T[b] / param.cop_dh + model.injload_p[b] / param.eta_pump

    model.totalload_inj_dh = pyo.Constraint(model.injvertex['dh'],rule = totalload_inj_dh)


    ############################# Costs ###########################################

    # costs for elec
    def costs_elec(model):
        return model.costs['elec'] == param.costs.elec * sum(
            model.cconspt[(b, 'elec')] for b in model.demvertex['elec']
        )

    model.costs_elec = pyo.Constraint(rule=costs_elec)

    # costs for heat
    def costs_heat(model):
        return model.costs['heat'] == param.costs.heat * sum(
            model.cconspt[(b, 'dh')] for b in model.demvertex['dh']
        )

    model.costs_heat = pyo.Constraint(rule=costs_heat)

    # additional capacity beyond existing infrastructure
    def injload_plus_def(model, b, s):
        if s == 'elec' and b in injload_elec_0:
            return model.injload_plus[(b, s)] >= model.injload[(b, s)] - injload_elec_0[b]
        # the lshp is sized on the heat it delivers, not on its electric input
        if s == 'dh' and b in injload_dh_0 and b in model.injvertex['dh']:
            return model.injload_plus[(b, s)] >= model.injload_T[b] - injload_dh_0[b]
        return pyo.Constraint.Skip

    model.injload_plus_def = pyo.Constraint(model.injvertex_all, model.carrier, rule=injload_plus_def)

    # costs for transformer upgrades at electric feed-in nodes
    def costs_trafo(model):
        return model.costs['trafo'] == beta_ann['trafo'] * param.costs.trafo * sum(model.injload_plus[(b, 'elec')] for b in model.injvertex['elec'])

    model.costs_trafo = pyo.Constraint(rule=costs_trafo)

    # costs for large-scale heat pump installation at district heating feed-in nodes
    if param.costs.lshp_fix > 0:
        def lshp_expand_bigM(model):
            return sum(model.injload_plus[(b, 'dh')] for b in model.injvertex['dh']) <= M_lshp * model.b_lshp_expand

        model.lshp_expand_bigM = pyo.Constraint(rule=lshp_expand_bigM)

    def costs_lshp(model):
        fix_term = param.costs.lshp_fix * model.b_lshp_expand if param.costs.lshp_fix > 0 else 0
        return model.costs['lshp'] == beta_ann['lshp'] * (
            param.costs.lshp * sum(model.injload_plus[(b, 'dh')] for b in model.injvertex['dh'])
            + fix_term
        )

    model.costs_lshp = pyo.Constraint(rule=costs_lshp)

    # circulation pump is an energy cost, at the same full-load hours as the demand side
    def costs_pump_op(model):
        return model.costs['pump_op'] == param.costs.elec * FULL_LOAD_HOURS_HEAT / 1000 * sum(
            model.injload_p[b] / param.eta_pump for b in model.injvertex['dh']
        )

    model.costs_pump_op = pyo.Constraint(rule=costs_pump_op)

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

    # costs for DH building-side installation only (connection costs go to costs_dh_connect)
    if hp_cost_mode == 'linear':
        if pw_retrofit:
            def costs_dh(model):
                return model.costs['dh_install'] == sum(
                    beta_ann['dh_install'] * (dh_slope_phi.get(b, 0) * (model.x_retro1[b] + model.x_retro2[b]) + dh_intercept_phi.get(b, 0)) * model.t[(b, 'dh')]
                    for b in model.demvertex_all)
        else:
            def costs_dh(model):
                return model.costs['dh_install'] == sum(
                    beta_ann['dh_install'] * (dh_slope_phi.get(b, 0) * model.x_retro[b] + dh_intercept_phi.get(b, 0)) * model.t[(b, 'dh')]
                    for b in model.demvertex_all)
    else:
        def costs_dh(model):
            return model.costs['dh_install'] == sum(
                beta_ann['dh_install'] * dh_fix_cost_total.get(b, 0) * model.t[(b, 'dh')]
                for b in model.demvertex_all)

    model.costs_dh = pyo.Constraint(rule=costs_dh)

    # costs for backbone electric cables only
    def costs_cable(model):
        return model.costs['cable'] == beta_ann['cable'] * (
            param.costs.cable * sum(edge_len[l] * (model.epar[(l, 'elec')] - epar_elec_0[l]) for l in model.edge if edge_all[l][1] not in model.demvertex_all))

    model.costs_cable = pyo.Constraint(rule=costs_cable)

    # costs for electric house connections (cluster edges)
    def costs_cable_hc(model):
        return model.costs['cable_hc'] == beta_ann['cable'] * (
            param.costs.cable_hc * sum(edge_len[l] * (model.epar[(l, 'elec')] - epar_elec_0[l]) for l in model.edge if edge_all[l][1] in model.demvertex_all))

    model.costs_cable_hc = pyo.Constraint(rule=costs_cable_hc)

    # costs for DH street connections per cluster: per metre of stub pipe, or per building
    def costs_dh_connect(model):
        hc_edges = [l for l in model.edge if edge_all[l][1] in model.demvertex_all]
        if param.hc_cost_by_length:
            return model.costs['dh_connect'] == beta_ann['pipe'] * sum(
                model.cost_m[l] * 1000 * edge_len[l] * model.epar[(l, 'dh')] * parallel_dh[l]
                for l in hc_edges)
        return model.costs['dh_connect'] == beta_ann['pipe'] * sum(
            dh_connect_scaled.get(edge_all[l][1], 0) * model.epar[(l, 'dh')]
            for l in hc_edges)

    model.costs_dh_connect = pyo.Constraint(rule=costs_dh_connect)

    # costs for backbone district heating pipes only
    def costs_pipe(model):
        return model.costs['pipe'] == beta_ann['pipe'] * sum(
            model.cost_m[l] * 1000 * edge_len[l] * model.epar[(l, 'dh')]
            for l in backbone_edges)

    model.costs_pipe = pyo.Constraint(rule=costs_pipe)

    # annualized retrofit investment costs (x_retro is normalized [0,1], multiply back by x_retro_max to get M€)
    # only the additional investment above x_retro_existing is counted (already-done portion already paid)
    if pw_retrofit:
        def costs_retrofit(model):
            return model.costs['retrofit'] == beta_ann['retrofit'] * sum(
                (model.x_retro1[b] + model.x_retro2[b] - x_retro_existing.get(b, 0.0)) * x_retro_max[b]
                for b in model.demvertex_all)
    else:
        def costs_retrofit(model):
            return model.costs['retrofit'] == beta_ann['retrofit'] * sum(
                (model.x_retro[b] - x_retro_existing.get(b, 0.0)) * x_retro_max[b]
                for b in model.demvertex_all)

    model.costs_retrofit = pyo.Constraint(rule=costs_retrofit)

    # annualized fixed renovation costs, proportional to normalized renovation progress x_retro in [0, 1]
    if pw_retrofit:
        def costs_retrofit_fix(model):
            return model.costs['retrofit_fix'] == beta_ann['retrofit'] * sum(
                fix_cost_total[b] * (model.x_retro1[b] + model.x_retro2[b] - x_retro_existing.get(b, 0.0))
                for b in model.demvertex_all
                if x_retro_max[b] > 0
            )
    else:
        def costs_retrofit_fix(model):
            return model.costs['retrofit_fix'] == beta_ann['retrofit'] * sum(
                fix_cost_total[b] * (model.x_retro[b] - x_retro_existing.get(b, 0.0))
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

    if upper_bound is not None:
        model.costs['total'].setub(upper_bound)

    if DEBUG_PRINT_MODEL:
        os.makedirs(DEBUG_MODEL_EXPORT_PATH, exist_ok=True)
        with open(DEBUG_MODEL_EXPORT_PATH / 'model_debug.txt', 'w') as _f:
            model.pprint(ostream=_f)

    return model
    
    

###############################################################################
##################### fix var before solve ####################################
###############################################################################


###############################################################################
############################ solver ###########################################
###############################################################################


def solve_model(model: ConcreteModel, solver: str = 'scip',
                extra_options: dict | None = None) -> tuple[ConcreteModel, object]:
    s = SolverFactory(solver)
    opts = {
        'limits/gap': 1e-4, 
        'limits/time': 120
        }
    if extra_options:
        opts.update(extra_options)
    result = s.solve(model, tee=True, options=opts)
    tc = result.solver.termination_condition
    if tc not in (TerminationCondition.optimal, TerminationCondition.feasible,
                 TerminationCondition.other, TerminationCondition.maxTimeLimit):
        raise SolverInfeasibleError(tc, result)
    if tc == TerminationCondition.maxTimeLimit and pyo.value(model.objective, exception=False) is None:
        raise SolverInfeasibleError(tc, result)
    if DEBUG_PRINT_MODEL:
        os.makedirs(DEBUG_MODEL_EXPORT_PATH, exist_ok=True)
        with open(DEBUG_MODEL_EXPORT_PATH / 'solution_debug.txt', 'w') as _f:
            model.display(ostream=_f)
    return model, result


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

    injconspt = None
    if hasattr(model, 'injconspt'):
        injconspt = EnergyCarrierType(
            elec=model.injconspt['elec'].value or 0.0,
            dh=model.injconspt['dh'].value or 0.0,
        )

    if model.find_component('dn_selected'):
        for l in model.edge:
            data_edges[l]['selected_dn_class'] = pyo.value(model.dn_selected[l])

    net_sol = OutputNetwork(
        id=identifier,
        name=name,
        costs=OutputCosts(**data_costs),
        vertices=[OutputNetworkVertex(**v) for v in data_vertices.values()],
        edges=[OutputNetworkEdge(**l) for l in data_edges.values()],
        injconspt=injconspt,
    )

    return net_sol
