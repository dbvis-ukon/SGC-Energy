from app.data_models.output_models import (
    OutputNetwork, OutputNetworkVertex, CleanNetworkOutput,
    CleanClusterOutput, ClusterCosts,
    CleanBuildingOutput, BuildingMeasure,
    CleanProviderOutput, ProviderCosts,
    CleanEdgeOutput, EdgeCosts,
    HeatTechnologyType, EnergyCarrierType,
)
from app.data_models.input_grid_model import InputGridNetwork, NetworkParams, InputUserNetwork
from app.data_models.retrofit_model import RetrofitRawCostFunction
from app.data_models.processing_types import ClusterRetrofitCostFunctionMap
from app.constants.network_defaults import DN_ALL, FULL_LOAD_HOURS_HEAT
from app.constants.units import EUR_TO_MEUR
from app.helper.network_helper import service_connection_eur, compute_x_retro_existing


def build_cluster_output(
    net_sol: OutputNetwork,
    net_input: InputGridNetwork,
    param: NetworkParams,
    hp_cost_mode: str = 'fix',
    user_input: InputUserNetwork | None = None,
) -> list[CleanClusterOutput]:
    input_lookup = {v.id: v for v in net_input.vertices if v.demand_node}
    costs = param.costs
    x_retro_existing = compute_x_retro_existing(user_input, set(input_lookup.keys()))

    # cluster edge lookup: demand_vertex_id -> (input_edge, solver_epar_elec)
    sol_edge_lookup = {e.id: e for e in net_sol.edges}
    demvertex_ids = {v.id for v in net_input.vertices if v.demand_node}
    cluster_edge_by_demand: dict[int, tuple[float, float]] = {}  # demand_id -> (edge_len, delta_epar_elec)
    for e in net_input.edges:
        if e.to_vertex_id in demvertex_ids:
            sol_e = sol_edge_lookup.get(e.id)
            epar_elec = sol_e.epar.elec if sol_e and sol_e.epar else 0.0
            delta_epar = max(0.0, epar_elec - (e.parallel_elec or 0))
            cluster_edge_by_demand[e.to_vertex_id] = (e.length_km or 0.0, delta_epar)

    result: list[CleanClusterOutput] = []
    for v in net_sol.vertices:
        if v.id not in input_lookup:
            continue
        inp = input_lookup[v.id]

        x_retro_eff = v.x_retro if v.x_retro is not None else (v.x_retro1 or 0.0) + (v.x_retro2 or 0.0)
        t_hp = v.t.hp if v.t is not None else 0.0
        t_dh = v.t.dh if v.t is not None else 0.0
        cconspt_elec = v.cconspt.elec if v.cconspt is not None else 0.0
        cconspt_dh = v.cconspt.dh if v.cconspt is not None else 0.0

        # operating costs (M€/a)
        cost_elec = costs.elec * cconspt_elec
        cost_heat = costs.heat * cconspt_dh

        # absolute investment costs (M€), no annuity factor
        if hp_cost_mode == 'linear' and inp.hp_cost_fn_linear is not None:
            cost_hp = (
                inp.hp_cost_fn_linear[0] * x_retro_eff * (inp.retrofit_x_max or 0.0)
                + inp.hp_cost_fn_linear[1]
            ) * t_hp
        else:
            cost_hp = (inp.hp_fix_cost_total or 0.0) * t_hp

        if hp_cost_mode == 'linear' and inp.dh_cost_fn_linear is not None:
            cost_dh_install = (
                inp.dh_cost_fn_linear[0] * x_retro_eff * (inp.retrofit_x_max or 0.0)
                + inp.dh_cost_fn_linear[1]
            ) * t_dh
        else:
            cost_dh_install = (inp.dh_fix_cost_total or 0.0) * t_dh
        cost_dh_connect = (inp.buildings_per_cluster or inp.consumers_per_cluster) * \
            service_connection_eur(param) * EUR_TO_MEUR * t_dh
        # net of already-renovated fraction (x_retro_lb), matching costs_retrofit in networkmodel.py
        x_retro_net = max(x_retro_eff - x_retro_existing.get(v.id, 0.0), 0.0)
        cost_retrofit = x_retro_net * (inp.retrofit_x_max or 0.0)
        cost_retrofit_fix = (inp.retrofit_fix_cost_total or 0.0) * x_retro_net

        edge_len, delta_epar = cluster_edge_by_demand.get(v.id, (0.0, 0.0))
        cost_cable_hc = costs.cable_hc * edge_len * delta_epar

        result.append(CleanClusterOutput(
            id=v.id,
            name=inp.name,
            t=v.t or HeatTechnologyType(dh=0.0, hp=0.0),
            cload=v.cload or EnergyCarrierType(elec=0.0, dh=0.0),
            cconspt=v.cconspt or EnergyCarrierType(elec=0.0, dh=0.0),
            x_retro=x_retro_eff,
            costs=ClusterCosts(
                elec=cost_elec,
                heat=cost_heat,
                hp=cost_hp,
                dh_install=cost_dh_install,
                dh_connect=cost_dh_connect,
                cable_hc=cost_cable_hc,
                retrofit=cost_retrofit,
                retrofit_fix=cost_retrofit_fix,
                total_opex=cost_elec + cost_heat,
                total_capex=cost_hp + cost_dh_install + cost_dh_connect + cost_cable_hc + cost_retrofit + cost_retrofit_fix,
            ),
        ))

    return result


def build_building_output(
    net_sol: OutputNetwork,
    net_input: InputGridNetwork,
    cluster_cost_functions: ClusterRetrofitCostFunctionMap,
    retrofit_costs: list[RetrofitRawCostFunction],
    param: NetworkParams,
    hp_cost_mode: str = 'fix',
    user_input: InputUserNetwork | None = None,
) -> list[CleanBuildingOutput]:
    input_lookup = {v.id: v for v in net_input.vertices if v.demand_node}
    rc_lookup = {rc.id: rc for rc in retrofit_costs}
    cop = param.cop
    costs = param.costs
    x_retro_existing = compute_x_retro_existing(user_input, set(input_lookup.keys()))

    result: list[CleanBuildingOutput] = []
    for v in net_sol.vertices:
        if v.id not in input_lookup or v.id not in cluster_cost_functions:
            continue
        inp = input_lookup[v.id]

        x_retro_eff = v.x_retro if v.x_retro is not None else (v.x_retro1 or 0.0) + (v.x_retro2 or 0.0)
        t_hp = v.t.hp if v.t is not None else 0.0
        t_dh = v.t.dh if v.t is not None else 0.0
        X_total = x_retro_eff * (inp.retrofit_x_max or 0.0)  # total cluster budget (M€), gross — sizes the merit-order walk below

        # share of the cluster's gross progress that is actually new investment (not x_retro_lb)
        x_retro_net = max(x_retro_eff - x_retro_existing.get(v.id, 0.0), 0.0)
        net_ratio = x_retro_net / x_retro_eff if x_retro_eff > 0 else 0.0

        steps = cluster_cost_functions[v.id]["merit_order_steps"]

        # allocate budget across merit-order steps: {building_id: {measure_key: applied_fraction}}
        applied_by_building: dict[int, dict[str, float]] = {}
        remaining = X_total
        for step in steps:
            if remaining <= 0:
                break
            step_cost_meur = step["costs_total"] * EUR_TO_MEUR
            fraction = min(1.0, remaining / step_cost_meur) if step_cost_meur > 0 else 0.0
            applied_by_building.setdefault(step["building_id"], {})[step["measure_key"]] = fraction
            remaining -= fraction * step_cost_meur

        for building_id in {s["building_id"] for s in steps}:
            rc = rc_lookup.get(building_id)
            if rc is None:
                continue
            applied = applied_by_building.get(building_id, {})
            building_steps = [s for s in steps if s["building_id"] == building_id]

            # per-building renovation progress x_retro_b in [0, 1]
            total_variable_cost = sum(s["costs_total"] for s in building_steps)
            applied_cost_eur = sum(applied.get(s["measure_key"], 0.0) * s["costs_total"] for s in building_steps)
            x_retro_b = applied_cost_eur / total_variable_cost if total_variable_cost > 0 else 0.0

            # remaining heat consumption
            savings_conspt = sum(applied.get(s["measure_key"], 0.0) * s["savings_energy_year"] for s in building_steps)
            remaining_q = max(rc.raw.old.Q_outg_year - savings_conspt, 0.0)
            conspt_h_kwh_per_sqm = remaining_q / rc.A_NFA if rc.A_NFA else 0.0
            conspt_dh_kwh_pa = remaining_q * t_dh
            conspt_e_kwh_pa = rc.Q_el_b_year + remaining_q * t_hp / cop
            el_cost = conspt_e_kwh_pa * costs.elec  # kWh/a * M€/GWh = €/a
            h_cost = conspt_dh_kwh_pa * costs.heat

            # HP cost
            if hp_cost_mode == 'linear':
                savings_hp = sum(applied.get(s["measure_key"], 0.0) * s["savings_hp_install_phi_costs"] for s in building_steps)
                cost_hp = max(rc.raw.old.hp_install_phi_costs - savings_hp, 0.0) * t_hp
            else:
                cost_hp = rc.raw.old.hp_install_phi_costs * t_hp

            # DH installation + house connection cost (€)
            if hp_cost_mode == 'linear':
                savings_dh = sum(applied.get(s["measure_key"], 0.0) * s["savings_dh_install_phi_costs"] for s in building_steps)
                cost_dh = max(rc.raw.old.dh_install_phi_costs - savings_dh, 0.0) + service_connection_eur(param)
            else:
                cost_dh = rc.raw.old.dh_install_phi_costs + service_connection_eur(param)

            # TODO: measure cost ignores x_retro_existing, unlike retrofit_cost below
            measures = [
                BuildingMeasure(
                    key=s["measure_key"],
                    applied=applied.get(s["measure_key"], 0.0),
                    cost=applied.get(s["measure_key"], 0.0) * s["costs_total"],
                    savings_kwh_pa=applied.get(s["measure_key"], 0.0) * s["savings_energy_year"],
                )
                for s in building_steps
                if applied.get(s["measure_key"], 0.0) > 0
            ]

            result.append(CleanBuildingOutput(
                id=building_id,
                cluster_id=v.id,
                x_retro_b=x_retro_b,
                A_NFA=rc.A_NFA,
                conspt_h_kwh_pa=remaining_q,
                conspt_h_kwh_per_sqm=conspt_h_kwh_per_sqm,
                conspt_dh_kwh_pa=conspt_dh_kwh_pa,
                conspt_e0_kwh_pa=rc.Q_el_b_year,
                conspt_e_kwh_pa=conspt_e_kwh_pa,
                el_cost=el_cost,
                h_cost=h_cost,
                retrofit_cost=applied_cost_eur * net_ratio,
                retrofit_fix_cost=rc.raw.fix.costs_total * x_retro_b * net_ratio,
                hp_cost=cost_hp,
                dh_cost=cost_dh * t_dh,
                measures=measures,
            ))

    return result


def _resolve_voltage(sol_v: OutputNetworkVertex | None) -> float | None:
    """U in the nonlinear model, sqrt(U_sq) in the DC-linear model — only one is set."""
    if sol_v is None:
        return None
    if sol_v.U is not None:
        return sol_v.U
    if sol_v.U_sq is not None:
        return sol_v.U_sq ** 0.5
    return None


def build_provider_output(
    net_sol: OutputNetwork,
    net_input: InputGridNetwork,
    source_to_transformer: dict[int, int],
    param: NetworkParams,
) -> list[CleanProviderOutput]:
    costs = param.costs
    input_lookup = {v.id: v for v in net_input.vertices}
    sol_lookup = {v.id: v for v in net_sol.vertices}

    source_ids = set(source_to_transformer.keys())
    transformer_ids = set(source_to_transformer.values())

    # nodes adjacent to at least one edge with active DH (epar.dh > 0)
    edge_endpoints = {e.id: (e.from_vertex_id, e.to_vertex_id) for e in net_input.edges}
    dh_active_nodes: set[int] = set()
    for e in net_sol.edges:
        if e.epar is not None and e.epar.dh > 0.5:
            endpoints = edge_endpoints.get(e.id)
            if endpoints:
                dh_active_nodes.add(endpoints[0])
                dh_active_nodes.add(endpoints[1])

    result: list[CleanProviderOutput] = []

    # LV_TRANSFORMER_KEY providers: injload/costs on source node, U/p/T on transformer node
    for v in net_sol.vertices:
        if v.id not in source_to_transformer:
            continue
        transformer_id = source_to_transformer[v.id]
        src = input_lookup.get(v.id)
        trafo = input_lookup.get(transformer_id)
        if src is None:
            continue

        injload_elec = v.injload.elec if v.injload is not None else 0.0
        injload_dh = v.injload.dh if v.injload is not None else 0.0
        injload_plus_elec = max(0.0, injload_elec - (src.trafo_mw_0 or 0.0))
        # mirrors costs_lshp/costs_pump_op: lshp sized on heat, pump billed as electricity
        injload_plus_dh = max(0.0, v.injload_T - (src.lshp_mw_0 or 0.0))
        pump_op = costs.elec * FULL_LOAD_HOURS_HEAT / 1000 * v.injload_p / param.eta_pump
        trafo_sol = sol_lookup.get(transformer_id)

        has_dh = transformer_id in dh_active_nodes
        result.append(CleanProviderOutput(
            id=transformer_id,
            name=trafo.name if trafo else v.name,
            injection_elec=src.injection_elec,
            injection_dh=src.injection_dh,
            injload=EnergyCarrierType(elec=injload_elec, dh=injload_dh),
            costs=ProviderCosts(
                trafo=costs.trafo * injload_plus_elec,
                lshp=costs.lshp * injload_plus_dh,
                pump_op=pump_op,
            ),
            U=_resolve_voltage(trafo_sol),
            p=trafo_sol.p if (trafo_sol and has_dh) else None,
            T=trafo_sol.T if (trafo_sol and has_dh) else None,
        ))

    # remaining providers (LV_DISTRIBUTION_KEY + virtual midpoints): no injection, physical state only
    for inp_v in net_input.vertices:
        if inp_v.demand_node or inp_v.id in source_ids or inp_v.id in transformer_ids:
            continue
        sol_v = sol_lookup.get(inp_v.id)
        has_dh = inp_v.id in dh_active_nodes
        result.append(CleanProviderOutput(
            id=inp_v.id,
            name=inp_v.name,
            injection_elec=False,
            injection_dh=False,
            injload=EnergyCarrierType(elec=0.0, dh=0.0),
            costs=ProviderCosts(trafo=0.0, lshp=0.0, pump_op=0.0),
            U=_resolve_voltage(sol_v),
            p=(sol_v.p if has_dh else None) if sol_v else None,
            T=(sol_v.T if has_dh else None) if sol_v else None,
        ))

    return result


def build_edge_output(
    net_sol: OutputNetwork,
    net_input: InputGridNetwork,
    source_to_transformer: dict[int, int],
    param: NetworkParams,
) -> list[CleanEdgeOutput]:
    costs = param.costs
    input_edge_lookup = {e.id: e for e in net_input.edges}
    input_vertex_lookup = {v.id: v for v in net_input.vertices}
    sol_vertex_lookup = {v.id: v for v in net_sol.vertices}

    demvertex_ids = {v.id for v in net_input.vertices if v.demand_node}
    source_ids = set(source_to_transformer.keys())

    result: list[CleanEdgeOutput] = []
    for e in net_sol.edges:
        inp = input_edge_lookup.get(e.id)
        if inp is None:
            continue
        if inp.from_vertex_id in source_ids or inp.to_vertex_id in source_ids:
            continue

        epar_elec_0 = inp.parallel_elec or 0
        epar_elec = e.epar.elec if e.epar is not None else 0.0
        epar_dh = e.epar.dh if e.epar is not None else 0.0
        edge_len = inp.length_km or 0.0
        cluster_id = inp.to_vertex_id if inp.to_vertex_id in demvertex_ids else None

        if cluster_id is not None:
            sol_v = sol_vertex_lookup.get(cluster_id)
            t_dh = sol_v.t.dh if (sol_v and sol_v.t) else 0.0
            # epar_dh for cluster edges is a free binary when pipe_hc=0; derive from t_dh instead
            epar_dh = t_dh * (inp.parallel_dh or 1)
            cost_cable = costs.cable_hc * edge_len * max(0.0, epar_elec - epar_elec_0)
            # mirrors costs_dh_connect in the model
            if param.hc_cost_by_length:
                dn = DN_ALL.get(e.selected_dn_class or '')
                cost_pipe = (dn["cost_eur_per_m"] * EUR_TO_MEUR * 1000 * edge_len * epar_dh) if dn else 0.0
            else:
                inp_v = input_vertex_lookup.get(cluster_id)
                cost_pipe = (inp_v.buildings_per_cluster or inp_v.consumers_per_cluster) * \
                    service_connection_eur(param) * EUR_TO_MEUR * t_dh if inp_v else 0.0
        else:
            cost_cable = costs.cable * edge_len * max(0.0, epar_elec - epar_elec_0)
            # mirrors costs_pipe in the model: catalog price of the assigned DN class
            dn = DN_ALL.get(e.selected_dn_class or '')
            cost_pipe = (dn["cost_eur_per_m"] * EUR_TO_MEUR * 1000 * edge_len * epar_dh) if dn else 0.0

        result.append(CleanEdgeOutput(
            id=e.id,
            name=inp.name,
            epar=EnergyCarrierType(elec=epar_elec, dh=epar_dh),
            costs=EdgeCosts(cable=cost_cable, pipe=cost_pipe),
            q=e.q,
            v=e.v,
            cluster_id=cluster_id,
            selected_dn_class=e.selected_dn_class,
        ))

    return result


def _aggregate_network_t_and_x_retro(
    clusters: list[CleanClusterOutput],
    net_input: InputGridNetwork,
) -> tuple[HeatTechnologyType, float]:
    input_lookup = {v.id: v for v in net_input.vertices if v.demand_node}
    total_buildings = sum((input_lookup[c.id].buildings_per_cluster or input_lookup[c.id].consumers_per_cluster) for c in clusters if c.id in input_lookup)
    total_budget = sum((input_lookup[c.id].retrofit_x_max or 0.0) for c in clusters if c.id in input_lookup)
    if total_buildings > 0:
        t_hp = sum(c.t.hp * (input_lookup[c.id].buildings_per_cluster or input_lookup[c.id].consumers_per_cluster) for c in clusters if c.id in input_lookup) / total_buildings
        t_dh = sum(c.t.dh * (input_lookup[c.id].buildings_per_cluster or input_lookup[c.id].consumers_per_cluster) for c in clusters if c.id in input_lookup) / total_buildings
    else:
        t_hp = t_dh = 0.0
    x_retro = (
        sum(c.x_retro * (input_lookup[c.id].retrofit_x_max or 0.0) for c in clusters if c.id in input_lookup) / total_budget
        if total_budget > 0 else 0.0
    )
    return HeatTechnologyType(hp=t_hp, dh=t_dh), x_retro


def build_clean_network_output(
    net_sol: OutputNetwork,
    net_input: InputGridNetwork,
    cluster_cost_functions: ClusterRetrofitCostFunctionMap,
    retrofit_costs: list[RetrofitRawCostFunction],
    source_to_transformer: dict[int, int],
    param: NetworkParams,
    hp_cost_mode: str = 'fix',
    user_input: InputUserNetwork | None = None,
) -> CleanNetworkOutput:
    clusters = build_cluster_output(net_sol, net_input, param, hp_cost_mode=hp_cost_mode, user_input=user_input)
    t_net, x_retro_net = _aggregate_network_t_and_x_retro(clusters, net_input)
    return CleanNetworkOutput(
        id=net_sol.id,
        name=net_sol.name,
        costs=net_sol.costs,
        injconspt=net_sol.injconspt,
        t=t_net,
        x_retro=x_retro_net,
        clusters=clusters,
        buildings=build_building_output(net_sol, net_input, cluster_cost_functions, retrofit_costs, param=param, hp_cost_mode=hp_cost_mode, user_input=user_input),
        providers=build_provider_output(net_sol, net_input, source_to_transformer, param),
        edges=build_edge_output(net_sol, net_input, source_to_transformer, param),
    )
