from app.data_models.output_models import (
    OutputNetwork, CleanNetworkOutput,
    CleanClusterOutput, ClusterCosts,
    CleanBuildingOutput, BuildingMeasure,
    CleanProviderOutput, ProviderCosts,
    CleanEdgeOutput, EdgeCosts,
    HeatTechnologyType, EnergyCarrierType,
)
from app.data_models.input_grid_model import InputGridNetwork
from app.data_models.retrofit_model import RetrofitRawCostFunction
from app.data_provider.processing.processing_types import ClusterRetrofitCostFunctionMap
from app.data_provider.processing.processing_constants.network_constants import KWH_TO_GWH, EUR_TO_MEUR
from app.opt_solver.network_math_model.parameter_values.default_param_network import DEFAULT_NETWORK_PARAMS


def build_cluster_output(
    net_sol: OutputNetwork,
    net_input: InputGridNetwork,
    hp_cost_mode: str = 'fix',
) -> list[CleanClusterOutput]:
    input_lookup = {v.id: v for v in net_input.vertices if v.demand_node}
    costs = DEFAULT_NETWORK_PARAMS.costs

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

        cost_dh = (inp.dh_cost_total or 0.0) * t_dh
        cost_retrofit = x_retro_eff * (inp.retrofit_x_max or 0.0)
        cost_retrofit_fix = (inp.retrofit_fix_cost_total or 0.0) * x_retro_eff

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
                dh=cost_dh,
                retrofit=cost_retrofit,
                retrofit_fix=cost_retrofit_fix,
                total_opex=cost_elec + cost_heat,
                total_capex=cost_hp + cost_dh + cost_retrofit + cost_retrofit_fix,
            ),
        ))

    return result


def build_building_output(
    net_sol: OutputNetwork,
    net_input: InputGridNetwork,
    cluster_cost_functions: ClusterRetrofitCostFunctionMap,
    retrofit_costs: list[RetrofitRawCostFunction],
    hp_cost_mode: str = 'fix',
) -> list[CleanBuildingOutput]:
    input_lookup = {v.id: v for v in net_input.vertices if v.demand_node}
    rc_lookup = {rc.id: rc for rc in retrofit_costs}

    result: list[CleanBuildingOutput] = []
    for v in net_sol.vertices:
        if v.id not in input_lookup or v.id not in cluster_cost_functions:
            continue
        inp = input_lookup[v.id]

        x_retro_eff = v.x_retro if v.x_retro is not None else (v.x_retro1 or 0.0) + (v.x_retro2 or 0.0)
        t_hp = v.t.hp if v.t is not None else 0.0
        t_dh = v.t.dh if v.t is not None else 0.0
        X_total = x_retro_eff * (inp.retrofit_x_max or 0.0)  # total cluster budget (M€)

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
            conspt_h_gwh_pa = max(rc.raw.old.Q_outg_year - savings_conspt, 0.0) * KWH_TO_GWH

            # HP cost
            if hp_cost_mode == 'linear':
                savings_hp = sum(applied.get(s["measure_key"], 0.0) * s["savings_hp_install_phi_costs"] for s in building_steps)
                cost_hp = max(rc.raw.old.hp_install_phi_costs - savings_hp, 0.0) * EUR_TO_MEUR * t_hp
            else:
                cost_hp = (rc.hp_install.costs if rc.hp_install is not None else 0.0) * EUR_TO_MEUR * t_hp

            measures = [
                BuildingMeasure(
                    key=s["measure_key"],
                    applied=applied.get(s["measure_key"], 0.0),
                    cost=applied.get(s["measure_key"], 0.0) * s["costs_total"] * EUR_TO_MEUR,
                    savings_gwh_pa=applied.get(s["measure_key"], 0.0) * s["savings_energy_year"] * KWH_TO_GWH,
                )
                for s in building_steps
                if applied.get(s["measure_key"], 0.0) > 0
            ]

            result.append(CleanBuildingOutput(
                id=building_id,
                cluster_id=v.id,
                x_retro_b=x_retro_b,
                conspt_h_gwh_pa=conspt_h_gwh_pa,
                conspt_e_gwh_pa=rc.Q_el_b_year * KWH_TO_GWH,
                retrofit_cost=applied_cost_eur * EUR_TO_MEUR,
                retrofit_fix_cost=rc.raw.fix.costs_total * EUR_TO_MEUR * x_retro_b,
                hp_cost=cost_hp,
                dh_cost=(
                    (rc.dh_install.costs if rc.dh_install is not None else 0.0)
                    + (rc.dh_connect.costs if rc.dh_connect is not None else 0.0)
                ) * EUR_TO_MEUR * t_dh,
                measures=measures,
            ))

    return result


def build_provider_output(
    net_sol: OutputNetwork,
    net_input: InputGridNetwork,
    source_to_transformer: dict[int, int],
) -> list[CleanProviderOutput]:
    costs = DEFAULT_NETWORK_PARAMS.costs
    input_lookup = {v.id: v for v in net_input.vertices}
    transformer_to_source = {v: k for k, v in source_to_transformer.items()}

    result: list[CleanProviderOutput] = []
    for v in net_sol.vertices:
        if v.id not in transformer_to_source:
            continue
        source_id = transformer_to_source[v.id]
        src = input_lookup.get(source_id)
        if src is None:
            continue

        injload_elec = v.injload.elec if v.injload is not None else 0.0
        injload_dh = v.injload.dh if v.injload is not None else 0.0

        result.append(CleanProviderOutput(
            id=v.id,
            name=v.name,
            injection_elec=src.injection_elec,
            injection_dh=src.injection_dh,
            injload=v.injload or EnergyCarrierType(elec=0.0, dh=0.0),
            injconspt=v.injconspt or EnergyCarrierType(elec=0.0, dh=0.0),
            costs=ProviderCosts(
                trafo=costs.trafo * injload_elec,
                pump=costs.pump * injload_dh,
            ),
        ))

    return result


def build_edge_output(
    net_sol: OutputNetwork,
    net_input: InputGridNetwork,
    source_to_transformer: dict[int, int],
) -> list[CleanEdgeOutput]:
    costs = DEFAULT_NETWORK_PARAMS.costs
    input_edge_lookup = {e.id: e for e in net_input.edges}

    demvertex_ids = {v.id for v in net_input.vertices if v.demand_node}
    source_ids = set(source_to_transformer.keys())
    skip_vertex_ids = demvertex_ids | source_ids

    result: list[CleanEdgeOutput] = []
    for e in net_sol.edges:
        inp = input_edge_lookup.get(e.id)
        if inp is None:
            continue
        # skip cluster edges (to demand node) and source edges (from/to source node)
        if inp.to_vertex_id in skip_vertex_ids or inp.from_vertex_id in source_ids:
            continue

        epar_elec_0 = inp.parallel_elec or 0
        epar_elec = e.epar.elec if e.epar is not None else 0.0
        epar_dh = e.epar.dh if e.epar is not None else 0.0
        edge_len = inp.length_km or 0.0

        cost_cable = costs.cable * edge_len * max(0.0, epar_elec - epar_elec_0)
        cost_pipe = costs.pipe * edge_len * epar_dh

        result.append(CleanEdgeOutput(
            id=e.id,
            name=inp.name,
            epar=e.epar or EnergyCarrierType(elec=0.0, dh=0.0),
            costs=EdgeCosts(
                cable=cost_cable,
                pipe=cost_pipe,
            ),
        ))

    return result


def build_clean_network_output(
    net_sol: OutputNetwork,
    net_input: InputGridNetwork,
    cluster_cost_functions: ClusterRetrofitCostFunctionMap,
    retrofit_costs: list[RetrofitRawCostFunction],
    source_to_transformer: dict[int, int],
    hp_cost_mode: str = 'fix',
) -> CleanNetworkOutput:
    return CleanNetworkOutput(
        id=net_sol.id,
        name=net_sol.name,
        costs=net_sol.costs,
        clusters=build_cluster_output(net_sol, net_input, hp_cost_mode=hp_cost_mode),
        buildings=build_building_output(net_sol, net_input, cluster_cost_functions, retrofit_costs, hp_cost_mode=hp_cost_mode),
        providers=build_provider_output(net_sol, net_input, source_to_transformer),
        edges=build_edge_output(net_sol, net_input, source_to_transformer),
    )
