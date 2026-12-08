from app.data_models.output_models import EnergyCarrierType
from app.data_models.input_grid_model import (
    InputGridNetwork, NetworkParams,
    CleanNetworkInput, CleanNetworkInputSummary, CleanClusterInput, CleanBuildingInput, CleanProviderInput, CleanEdgeInput,
)
from app.data_models.retrofit_model import RetrofitRawCostFunction
from app.data_models.back_end_model_data import CleanPlotData
from app.data_models.processing_types import ClusterType, MergedBuildingData
from app.constants.units import EUR_TO_MEUR
from app.helper.network_helper import service_connection_eur


def build_cluster_input(net_input: InputGridNetwork, param: NetworkParams) -> list[CleanClusterInput]:
    result: list[CleanClusterInput] = []
    for v in net_input.vertices:
        if not v.demand_node:
            continue

        n_buildings = v.buildings_per_cluster or v.consumers_per_cluster
        result.append(CleanClusterInput(
            id=v.id,
            name=v.name,
            conspt_h_gwh_pa=v.conspt_h_gwh_pa,
            conspt_e_gwh_pa=v.conspt_e_gwh_pa,
            load_h_mw=v.load_h_mw,
            load_e_mw=v.load_e_mw,
            consumers_per_cluster=v.consumers_per_cluster,
            buildings_per_cluster=n_buildings,
            retrofit_x_max=v.retrofit_x_max or 0.0,
            retrofit_fix_cost_total=v.retrofit_fix_cost_total or 0.0,
            hp_cost_baseline=v.hp_cost_fn_linear[1] if v.hp_cost_fn_linear else 0.0,
            dh_cost_baseline=v.dh_cost_fn_linear[1] if v.dh_cost_fn_linear else 0.0,
            dh_connect_total=n_buildings * service_connection_eur(param) * EUR_TO_MEUR,
        ))

    return result


def build_building_input(
    clusters: ClusterType,
    plots: list[CleanPlotData],
    merged_buildings: list[MergedBuildingData],
    retrofit_costs: list[RetrofitRawCostFunction],
    param: NetworkParams,
) -> list[CleanBuildingInput]:
    merged_by_plot_id: dict[int, list[MergedBuildingData]] = {}
    for mb in merged_buildings:
        merged_by_plot_id.setdefault(mb["id_plot"], []).append(mb)
    retrofit_costs_by_id = {rc.id: rc for rc in retrofit_costs}

    # link each building to the cluster it was assigned to during grid processing
    building_to_cluster: dict[int, int] = {}
    for cluster_id, cluster in clusters.items():
        for plot_idx in cluster["plot_ids"]:
            plot_id = plots[plot_idx]["id"]
            for mb in merged_by_plot_id.get(plot_id, []):
                building_to_cluster[mb["id"]] = cluster_id

    result: list[CleanBuildingInput] = []
    for building_id, cluster_id in building_to_cluster.items():
        rc = retrofit_costs_by_id.get(building_id)
        if rc is None:
            continue

        result.append(CleanBuildingInput(
            id=rc.id,
            name=rc.name,
            cluster_id=cluster_id,
            A_NFA=rc.A_NFA,
            conspt_h_kwh_pa=rc.raw.old.Q_outg_year,
            conspt_h_kwh_per_sqm=rc.raw.old.Q_outg_year_per_sqm,
            conspt_e0_kwh_pa=rc.Q_el_b_year,
            Phi_h_max=rc.raw.old.Phi_h_max,
            retrofit_cost_total=rc.new.costs_total,
            retrofit_fix_cost=rc.raw.fix.costs_total,
            retrofit_savings_kwh_pa=rc.new.savings_energy_year,
            hp_install_cost=rc.raw.old.hp_install_phi_costs,
            dh_install_cost=rc.raw.old.dh_install_phi_costs,
            dh_connect_cost=service_connection_eur(param),
        ))

    return result


def build_provider_input(
    net_input: InputGridNetwork,
    source_to_transformer: dict[int, int],
) -> list[CleanProviderInput]:
    input_lookup = {v.id: v for v in net_input.vertices}
    transformer_to_source = {provider_id: source_id for source_id, provider_id in source_to_transformer.items()}
    source_ids = set(source_to_transformer.keys())
    transformer_ids = set(source_to_transformer.values())

    result: list[CleanProviderInput] = []
    for v in net_input.vertices:
        if v.id not in transformer_to_source:
            continue
        source_id = transformer_to_source[v.id]
        src = input_lookup.get(source_id)
        if src is None:
            continue
        result.append(CleanProviderInput(
            id=v.id,
            name=v.name,
            source=True,
            injection_elec=src.injection_elec,
            injection_dh=src.injection_dh,
        ))

    for v in net_input.vertices:
        if v.demand_node or v.id in source_ids or v.id in transformer_ids:
            continue
        result.append(CleanProviderInput(
            id=v.id,
            name=v.name,
            source=False,
            injection_elec=False,
            injection_dh=False,
        ))

    return result


def build_edge_input(
    net_input: InputGridNetwork,
    source_to_transformer: dict[int, int],
) -> list[CleanEdgeInput]:
    demvertex_ids = {v.id for v in net_input.vertices if v.demand_node}
    source_ids = set(source_to_transformer.keys())

    result: list[CleanEdgeInput] = []
    for e in net_input.edges:
        if e.from_vertex_id in source_ids or e.to_vertex_id in source_ids:
            continue
        cluster_id = e.to_vertex_id if e.to_vertex_id in demvertex_ids else None
        result.append(CleanEdgeInput(
            id=e.id,
            name=e.name,
            epar=EnergyCarrierType(elec=e.parallel_elec, dh=0),
            length_km=e.length_km,
            cluster_id=cluster_id,
        ))

    return result


def build_clean_network_input(
    net_input: InputGridNetwork,
    clusters: ClusterType,
    plots: list[CleanPlotData],
    merged_buildings: list[MergedBuildingData],
    retrofit_costs: list[RetrofitRawCostFunction],
    source_to_transformer: dict[int, int],
    param: NetworkParams,
) -> CleanNetworkInput:
    cluster_inputs = build_cluster_input(net_input, param)
    summary = CleanNetworkInputSummary(
        n_consumers=sum(c.consumers_per_cluster for c in cluster_inputs),
        load=EnergyCarrierType(
            elec=sum(c.load_e_mw for c in cluster_inputs),
            dh=sum(c.load_h_mw for c in cluster_inputs),
        ),
        conspt=EnergyCarrierType(
            elec=sum(c.conspt_e_gwh_pa for c in cluster_inputs),
            dh=sum(c.conspt_h_gwh_pa for c in cluster_inputs),
        ),
        retrofit_cost_total=sum(c.retrofit_x_max for c in cluster_inputs),
        retrofit_fix_cost_total=sum(c.retrofit_fix_cost_total for c in cluster_inputs),
        hp_cost_total=sum(c.hp_cost_baseline for c in cluster_inputs),
        dh_cost_total=sum(c.dh_cost_baseline for c in cluster_inputs),
        dh_connect_total=sum(c.dh_connect_total for c in cluster_inputs),
    )
    return CleanNetworkInput(
        id=net_input.id,
        name=net_input.name,
        summary=summary,
        clusters=cluster_inputs,
        buildings=build_building_input(clusters, plots, merged_buildings, retrofit_costs, param),
        providers=build_provider_input(net_input, source_to_transformer),
        edges=build_edge_input(net_input, source_to_transformer),
    )
