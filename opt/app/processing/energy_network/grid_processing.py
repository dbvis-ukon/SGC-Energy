import geopandas as gpd
import matplotlib.transforms as mtransforms
import numpy as np
from matplotlib import pyplot as plt
from shapely import Point
from shapely.geometry import shape
from shapely.geometry.linestring import LineString

from app.config.base_paths import DEBUG_GRID_PATH
from app.config.data_patches import EXCLUDED_ADDRESSES
from app.config.debug_flags import DEBUG_FLAG_FULL_NETWORK, DEBUG_FLAG_CLUSTER, DEBUG_FLAG_CLUSTER_COST, \
    DEBUG_PROVIDER_ID
from app.data_models.back_end_model_data import GridNode, GridEdge, CableTypeLookup, CleanPlotData, LOCALIZED_CRS, \
    WGS84_CRS, EdgeId_int, LV_TRANSFORMER_KEY, LV_DISTRIBUTION_KEY
from app.data_models.back_end_model_data import NodeId_int
from app.data_models.input_grid_model import InputGridNetwork, InputNetworkEdge, InputNetworkVertex
from app.data_models.retrofit_model import RetrofitRawCostFunction, InputHouseData
from app.processing.energy_network.grid_clustering import get_nearest_provider_clustering, \
    add_midpoint_providers, rebuild_reachability_maps
from app.processing.energy_network.grid_filtering import filter_grid
from app.processing.energy_network.retrofit_costs_cluster import build_all_cluster_retrofit_cost_functions
from app.constants.network_defaults import NETWORK_EDGE_DEFAULTS, \
    NETWORK_VERTEX_DEFAULTS, SOURCE_VERTEX_DEFAULTS, SOURCE_EDGE_DEFAULTS, FULL_LOAD_HOURS_HEAT, SIMULTANEITY_FACTOR
from app.constants.units import KWH_TO_GWH, GWH_TO_MWH
from app.data_models.processing_types import MultiReachabilityMap, ClusterType, ClusterByProviderType, \
    MergedBuildingData, ClusterRetrofitCostFunctionMap


def build_network_edges(
        provider_reachability: MultiReachabilityMap,
        edge_length: dict[EdgeId_int, float],
        grid_edge_dict: dict[EdgeId_int, GridEdge],
        cable_lookup: CableTypeLookup,
) -> list[InputNetworkEdge]:
    edges: list[InputNetworkEdge] = []
    seen_pairs: set[tuple[NodeId_int, NodeId_int]] = set()
    edge_id = 0

    for provider_a, reachable in provider_reachability.items():
        for provider_b, info in reachable.items():
            pair = (min(provider_a, provider_b), max(provider_a, provider_b))
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)

            parallel_elec = info["parallel_elec"]
            edge_ids = info["edges"]

            total_length_m = 0.0
            weighted_resistance = 0.0
            valid_ampacities: list[float] = []

            for eid in edge_ids:
                grid_edge = grid_edge_dict.get(eid)
                if grid_edge is None:
                    continue
                cable = cable_lookup.get(grid_edge["cable_type"])
                if cable is None:
                    continue
                l = edge_length.get(eid, 0.0)
                total_length_m += l
                weighted_resistance += cable["resistance"] * l
                if cable["ampacity_earth"] > 0.01:
                    valid_ampacities.append(cable["ampacity_earth"])

            length_km = (total_length_m / max(parallel_elec, 1)) / 1000 if total_length_m > 0 else \
            NETWORK_EDGE_DEFAULTS["length_km"]
            ohm_per_km = weighted_resistance / total_length_m if total_length_m > 0 else NETWORK_EDGE_DEFAULTS[
                "ohm_per_km"]
            max_i_ka = min(valid_ampacities) if valid_ampacities else NETWORK_EDGE_DEFAULTS["max_i_ka"]

            edges.append(InputNetworkEdge(
                id=edge_id,
                name=None,
                from_vertex_id=provider_a,
                to_vertex_id=provider_b,
                **{
                    **NETWORK_EDGE_DEFAULTS,
                    "length_km": length_km,
                    "ohm_per_km": ohm_per_km,
                    "max_i_ka": max_i_ka,
                    "parallel_elec": parallel_elec,
                    "no_elec": False,
                }
            ))
            edge_id += 1

    return edges


def build_network_vertices(
        provider_node_ids: set[NodeId_int],
        grid_nodes: list[GridNode],
        node_lookup: dict[NodeId_int, int],
        split_pairs: dict[tuple[NodeId_int, NodeId_int], NodeId_int] | None = None,
) -> list[InputNetworkVertex]:
    vp_id_to_pair = {vp: pair for pair, vp in (split_pairs or {}).items()}
    vertices: list[InputNetworkVertex] = []

    for provider_id in provider_node_ids:
        node = grid_nodes[node_lookup[provider_id]]
        if provider_id in vp_id_to_pair:
            a, b = vp_id_to_pair[provider_id]
            name_a = grid_nodes[node_lookup[a]]["name"] or str(a)
            name_b = grid_nodes[node_lookup[b]]["name"] or str(b)
            name = f"VP_{name_a}_{name_b}"
        else:
            name = node["name"]

        vertices.append(InputNetworkVertex(
            id=provider_id,
            name=name,
            **NETWORK_VERTEX_DEFAULTS,
        ))

    return vertices


def assign_cluster_ids(
        clusters_by_provider: ClusterByProviderType,
        start_id: int,
) -> tuple[ClusterType, dict[int, NodeId_int], int]:
    """
    Assigns actual cluster vertex ids to every provider cluster that has at least one plot,
    re-keying the clustering result from provider_id to the assigned cluster id.
    Returns (clusters, cluster_to_provider, next_id).
    """
    clusters: ClusterType = {}
    cluster_to_provider: dict[int, NodeId_int] = {}
    next_id = start_id

    for provider_id, cluster in clusters_by_provider.items():
        if not cluster["plot_ids"]:
            continue

        clusters[next_id] = cluster
        cluster_to_provider[next_id] = provider_id
        next_id += 1

    return clusters, cluster_to_provider, next_id


def build_cluster_vertices(
        clusters: ClusterType,
        grid_nodes: list[GridNode],
        node_lookup: dict[NodeId_int, int],
        plots: list[CleanPlotData],
        merged_by_plot_id: dict[int, list[MergedBuildingData]],
        retrofit_costs_by_id: dict[int, RetrofitRawCostFunction],
        cluster_retrofit_cost_functions: dict,
        input_houses_by_id: dict[int, InputHouseData],
) -> list[InputNetworkVertex]:
    vertices: list[InputNetworkVertex] = []

    for cluster_id, cluster in clusters.items():
        provider_id = cluster["provider_id"]
        node = grid_nodes[node_lookup[provider_id]]
        provider_name = node["name"]
        name = f"{provider_name}_cluster" if provider_name else f"cluster_{provider_id}"

        Q_el_kwh = sum(
            retrofit_costs_by_id[mb["id"]].Q_el_b_year
            for plot_idx in cluster["plot_ids"]
            for mb in merged_by_plot_id.get(plots[plot_idx]["id"], [])
            if mb["id"] in retrofit_costs_by_id
        )
        Q_h_kwh = sum(
            retrofit_costs_by_id[mb["id"]].raw.old.Q_outg_year
            for plot_idx in cluster["plot_ids"]
            for mb in merged_by_plot_id.get(plots[plot_idx]["id"], [])
            if mb["id"] in retrofit_costs_by_id
        )
        conspt_e = Q_el_kwh * KWH_TO_GWH
        conspt_h = Q_h_kwh * KWH_TO_GWH

        n_buildings = sum(
            1
            for plot_idx in cluster["plot_ids"]
            for mb in merged_by_plot_id.get(plots[plot_idx]["id"], [])
            if mb["id"] in input_houses_by_id
        )
        coincidence_e = 0.1 + 0.9 / np.sqrt(max(n_buildings, 1))
        load_e_kw = sum(
            24.62358973 * np.log(input_houses_by_id[mb["id"]].n_hu + 1.03085352) + (-3.34242191)
            for plot_idx in cluster["plot_ids"]
            for mb in merged_by_plot_id.get(plots[plot_idx]["id"], [])
            if mb["id"] in input_houses_by_id
        )
        load_e_mw = load_e_kw * coincidence_e / 1000.0
        load_h_mw = conspt_h * GWH_TO_MWH / FULL_LOAD_HOURS_HEAT * SIMULTANEITY_FACTOR

        cost_fn = cluster_retrofit_cost_functions.get(cluster_id)
        retrofit_x_max = cost_fn["raw_conspt"][0][-1] if cost_fn else 0.0
        retrofit_fix_cost_total = cost_fn["fix_cost_total"] if cost_fn else 0.0
        retrofit_cost_fn_linear = cost_fn["linear_conspt"] if cost_fn else (0.0, conspt_h)
        retrofit_cost_fn_piecewise = cost_fn["piecewise_linear_conspt"] if cost_fn else (0.0, 0.0, conspt_h, 0.0)
        retrofit_cost_fn_linear_load = cost_fn["linear_load"] if cost_fn else (0.0, load_h_mw)
        retrofit_cost_fn_piecewise_load = cost_fn["piecewise_linear_load"] if cost_fn else (0.0, 0.0, load_h_mw, 0.0)
        hp_fix_cost_total = cost_fn["hp_fix_cost_total"] if cost_fn else 0.0
        hp_cost_fn_linear = cost_fn["linear_hp_cost"] if cost_fn else (0.0, 0.0)
        hp_cost_fn_piecewise = cost_fn["piecewise_linear_hp_cost"] if cost_fn else (0.0, 0.0, 0.0, 0.0)
        dh_fix_cost_total = cost_fn["dh_fix_cost_total"] if cost_fn else 0.0
        dh_cost_fn_linear = cost_fn["linear_dh_cost"] if cost_fn else (0.0, 0.0)
        buildings_per_cluster = cost_fn["n_buildings"] if cost_fn else len(cluster["consumers"])

        vertices.append(InputNetworkVertex(
            id=cluster_id,
            name=name,
            **{
                **NETWORK_VERTEX_DEFAULTS,
                "demand_node": True,
                "consumers_per_cluster": len(cluster["consumers"]),
                "conspt_e_gwh_pa": conspt_e,
                "conspt_h_gwh_pa": conspt_h,
                "load_e_mw": load_e_mw,
                "load_h_mw": load_h_mw,
                "retrofit_x_max": retrofit_x_max,
                "retrofit_fix_cost_total": retrofit_fix_cost_total,
                "retrofit_cost_fn_linear": retrofit_cost_fn_linear,
                "retrofit_cost_fn_linear_load": retrofit_cost_fn_linear_load,
                "retrofit_cost_fn_piecewise": retrofit_cost_fn_piecewise,
                "retrofit_cost_fn_piecewise_load": retrofit_cost_fn_piecewise_load,
                "hp_fix_cost_total": hp_fix_cost_total,
                "hp_cost_fn_linear": hp_cost_fn_linear,
                "hp_cost_fn_piecewise": hp_cost_fn_piecewise,
                "dh_fix_cost_total": dh_fix_cost_total,
                "dh_cost_fn_linear": dh_cost_fn_linear,
                "buildings_per_cluster": buildings_per_cluster,
            }
        ))

    return vertices


def build_cluster_edges(
        clusters: ClusterType,
        edge_length: dict[EdgeId_int, float],
        grid_edge_dict: dict[EdgeId_int, GridEdge],
        cable_lookup: CableTypeLookup,
        start_edge_id: int,
        n_buildings_by_cluster: dict[int, int],
) -> list[InputNetworkEdge]:
    edges: list[InputNetworkEdge] = []

    for edge_id, (cluster_id, cluster) in enumerate(clusters.items(), start=start_edge_id):
        provider_id = cluster["provider_id"]
        cluster_consumers = cluster["consumers"]
        n_consumers = len(cluster_consumers)

        all_edges: set[EdgeId_int] = set()
        for path_edges in cluster_consumers.values():
            all_edges.update(path_edges)

        total_length_m = 0.0
        weighted_resistance = 0.0
        valid_ampacities: list[float] = []

        for eid in all_edges:
            grid_edge = grid_edge_dict.get(eid)
            if grid_edge is None:
                continue
            cable = cable_lookup.get(grid_edge["cable_type"])
            if cable is None:
                continue
            l = edge_length.get(eid, 0.0)
            total_length_m += l
            weighted_resistance += cable["resistance"] * l
            if cable["ampacity_earth"] > 0.01:
                valid_ampacities.append(cable["ampacity_earth"])

        length_km = (total_length_m / max(n_consumers, 1)) / 1000 if total_length_m > 0 else NETWORK_EDGE_DEFAULTS[
            "length_km"]
        ohm_per_km = weighted_resistance / total_length_m if total_length_m > 0 else NETWORK_EDGE_DEFAULTS["ohm_per_km"]
        max_i_ka = min(valid_ampacities) if valid_ampacities else NETWORK_EDGE_DEFAULTS["max_i_ka"]

        edges.append(InputNetworkEdge(
            id=edge_id,
            name=None,
            from_vertex_id=provider_id,
            to_vertex_id=cluster_id,
            **{
                **NETWORK_EDGE_DEFAULTS,
                "length_km": length_km,
                "ohm_per_km": ohm_per_km,
                "max_i_ka": max_i_ka,
                "parallel_elec": n_consumers,
                "parallel_dh": n_buildings_by_cluster.get(cluster_id, n_consumers),
                "no_elec": False,
            }
        ))

    return edges


def build_source_vertices(
        provider_node_ids: set[NodeId_int],
        grid_nodes: list[GridNode],
        node_lookup: dict[NodeId_int, int],
        start_id: int,
) -> tuple[list[InputNetworkVertex], dict[int, NodeId_int], int]:
    vertices: list[InputNetworkVertex] = []
    source_to_transformer: dict[int, NodeId_int] = {}
    next_id = start_id

    for provider_id in provider_node_ids:
        node = grid_nodes[node_lookup[provider_id]]
        if node["type"] != LV_TRANSFORMER_KEY:
            continue

        transformer_name = node["name"]
        name = f"{transformer_name}_source" if transformer_name else f"source_{provider_id}"

        vertices.append(InputNetworkVertex(
            id=next_id,
            name=name,
            **SOURCE_VERTEX_DEFAULTS,
        ))
        source_to_transformer[next_id] = provider_id
        next_id += 1

    return vertices, source_to_transformer, next_id


def build_source_edges(
        source_to_transformer: dict[int, NodeId_int],
        start_edge_id: int,
) -> list[InputNetworkEdge]:
    edges: list[InputNetworkEdge] = []

    for edge_id, (source_id, transformer_id) in enumerate(source_to_transformer.items(), start=start_edge_id):
        edges.append(InputNetworkEdge(
            id=edge_id,
            name=None,
            from_vertex_id=source_id,
            to_vertex_id=transformer_id,
            **SOURCE_EDGE_DEFAULTS,
        ))

    return edges


def process_grid(
        grid_nodes: list[GridNode],
        grid_edges: list[GridEdge],
        cable_lookup: CableTypeLookup,
        plots: list[CleanPlotData],
        retrofit_costs: list[RetrofitRawCostFunction],
        merged_buildings: list[MergedBuildingData],
        input_houses: list[InputHouseData],
) -> tuple[InputGridNetwork, ClusterType, ClusterRetrofitCostFunctionMap, dict[int, int], MultiReachabilityMap]:
    merged_buildings = [
        mb for mb in merged_buildings
        if (mb["meta"]["address"]["street"], mb["meta"]["address"]["number"]) not in EXCLUDED_ADDRESSES
    ]

    #### Filtering and mapping reachability to houses on plots with a consumer node
    (provider_node_ids,
     consumer_node_ids,
     node_lookup,
     curr_edge_ids,
     provider_reachability,  # MultiReachabilityMap
     consumer_reachability,
     plot_to_consumer_node,
     consumer_node_to_plot,
     not_connected_plots,
     edge_length
     ) = filter_grid(grid_nodes, grid_edges, plots)

    grid_edge_dict: dict[EdgeId_int, GridEdge] = {edge["edge_id"]: edge for edge in grid_edges if
                                                  edge["edge_id"] in curr_edge_ids}

    transformer_node_ids = {node["node_id"] for node in grid_nodes if node["type"] == LV_TRANSFORMER_KEY}
    all_provider_node_ids = transformer_node_ids | {node["node_id"] for node in grid_nodes if
                                                    node["type"] == LV_DISTRIBUTION_KEY}
    provider_node_ids, split_pairs = add_midpoint_providers(
        provider_node_ids, consumer_node_ids, transformer_node_ids,
        consumer_reachability, provider_reachability, grid_edge_dict, edge_length,
    )
    consumer_reachability, provider_reachability = rebuild_reachability_maps(
        grid_edges, consumer_node_ids, provider_node_ids, all_provider_node_ids, split_pairs,
    )

    # only consider consumers on plots that have actual residential merged buildings
    merged_plot_ids = {mb["id_plot"] for mb in merged_buildings}
    valid_plot_indices = {idx for idx, plot in enumerate(plots) if plot["id"] in merged_plot_ids}
    filtered_consumer_node_to_plot = {
        cid: pidx for cid, pidx in consumer_node_to_plot.items()
        if pidx in valid_plot_indices
    }

    # clusters_by_provider = get_reachability_clustering(consumer_reachability, provider_node_ids, grid_edge_dict)
    clusters_by_provider = get_nearest_provider_clustering(
        consumer_reachability, provider_node_ids, grid_edge_dict,
        filtered_consumer_node_to_plot, plot_to_consumer_node,
    )

    start_id = max(node["node_id"] for node in grid_nodes) + 1
    clusters, cluster_to_provider, next_id = assign_cluster_ids(clusters_by_provider, start_id)
    provider_to_cluster_id: dict[NodeId_int, int] = {pid: cid for cid, pid in cluster_to_provider.items()}

    network_edges = build_network_edges(provider_reachability, edge_length, grid_edge_dict, cable_lookup)
    # parallel_provider_edges = [(e.from_vertex_id, e.to_vertex_id, e.parallel_elec) for e in network_edges if e.parallel_elec > 1]
    # print(f"[process_grid] Provider pairs with parallel_elec > 1: {len(parallel_provider_edges)}")
    # for a, b, p in sorted(parallel_provider_edges, key=lambda x: -x[2]):
    #     name_a = grid_nodes[node_lookup[a]]["name"] or str(a)
    #     name_b = grid_nodes[node_lookup[b]]["name"] or str(b)
    #     print(f"  {name_a} (id={a}) <-> {name_b} (id={b}): parallel_elec={p}")

    network_vertices = build_network_vertices(provider_node_ids, grid_nodes, node_lookup, split_pairs)
    # print(f"Built {len(network_vertices)} network vertices")
    # print(network_vertices[0] if network_vertices else "No vertices built")

    merged_by_plot_id: dict[int, list[MergedBuildingData]] = {}
    for mb in merged_buildings:
        merged_by_plot_id.setdefault(mb["id_plot"], []).append(mb)
    retrofit_costs_by_id: dict[int, RetrofitRawCostFunction] = {rc.id: rc for rc in retrofit_costs}
    input_houses_by_id: dict[int, InputHouseData] = {h.id: h for h in input_houses}

    cluster_retrofit_cost_functions = build_all_cluster_retrofit_cost_functions(
        clusters, plots, merged_by_plot_id, retrofit_costs
    )
    # print(f"Built cost functions for {len(cluster_retrofit_cost_functions)} clusters")

    cluster_vertices = build_cluster_vertices(
        clusters, grid_nodes, node_lookup,
        plots, merged_by_plot_id, retrofit_costs_by_id,
        cluster_retrofit_cost_functions,
        input_houses_by_id,
    )
    # print(f"Built {len(cluster_vertices)} cluster vertices")
    # print(cluster_vertices[0] if cluster_vertices else "No cluster vertices built")
    providers_without_cluster = set(clusters_by_provider.keys()) - set(cluster_to_provider.values())
    for pid in providers_without_cluster:
        node = grid_nodes[node_lookup[pid]]
        print(f"Provider without cluster: {node['name'] or pid} (id={pid})")

    n_buildings_by_cluster = {
        cid: cost_fn["n_buildings"]
        for cid, cost_fn in cluster_retrofit_cost_functions.items()
        if "n_buildings" in cost_fn
    }
    cluster_edges = build_cluster_edges(
        clusters, edge_length, grid_edge_dict, cable_lookup, len(network_edges),
        n_buildings_by_cluster,
    )
    # print(f"Built {len(cluster_edges)} cluster edges")

    source_vertices, source_to_transformer, next_id = build_source_vertices(
        provider_node_ids, grid_nodes, node_lookup, next_id
    )
    # print(f"Built {len(source_vertices)} source vertices")
    # print(source_vertices[0] if source_vertices else "No source vertices built")

    source_edges = build_source_edges(
        source_to_transformer, len(network_edges) + len(cluster_edges)
    )
    # print(f"Built {len(source_edges)} source edges")

    if DEBUG_FLAG_FULL_NETWORK or DEBUG_FLAG_CLUSTER or DEBUG_FLAG_CLUSTER_COST:
        DEBUG_GRID_PATH.mkdir(parents=True, exist_ok=True)

    if DEBUG_FLAG_FULL_NETWORK:

        # filtered_plots = [plot for plot in plots if plot["house_buildings"]]
        # filtered_plots = [plot for plot in plots if plot["id"] in plot_to_special_node.keys()]
        filtered_plots = [plot for plot in plots if plot["id"] in not_connected_plots]
        plots_gdf = gpd.GeoDataFrame(
            filtered_plots,
            geometry=[shape(plot["model"]) for plot in filtered_plots],
            crs=WGS84_CRS
        )

        consumer_nodes = [node for node in grid_nodes if node["node_id"] in consumer_node_ids]
        # print(consumer_nodes)
        consumer_nodes_gdf = gpd.GeoDataFrame(
            consumer_nodes,
            geometry=[Point(xy) for xy in [node["coord"] for node in consumer_nodes]],
            crs=LOCALIZED_CRS,
        )

        provider_nodes = [node for node in grid_nodes if node["node_id"] in provider_node_ids]
        # print(provider_nodes)
        provider_nodes_gdf = gpd.GeoDataFrame(
            provider_nodes,
            geometry=[Point(xy) for xy in [node["coord"] for node in provider_nodes]],
            crs=LOCALIZED_CRS,
        )

        render_edges = []
        for edge in grid_edge_dict.values():
            a, b = edge["node_ids"]
            render_edges.append(
                {
                    "id": edge["edge_id"],
                    "geometry": LineString([grid_nodes[node_lookup[a]]["coord"], grid_nodes[node_lookup[b]]["coord"]])
                }
            )

        edges_gdf = gpd.GeoDataFrame(
            render_edges,
            geometry="geometry",
            crs=WGS84_CRS
        )

        fig, ax = plt.subplots(figsize=(20, 20))
        # Background
        # plots_gdf.plot(ax=ax, color='aquamarine', edgecolor='gray', alpha=0.2)

        # highlight important nodes
        provider_nodes_gdf.plot(ax=ax, color='red', edgecolor='gray', alpha=0.8, markersize=50)
        consumer_nodes_gdf.plot(ax=ax, color='blue', edgecolor='gray', alpha=0.8, markersize=20)

        edges_gdf.plot(ax=ax, color='deepskyblue', edgecolor='grey', alpha=0.4)
        # edge_gdf[edge_gdf["type"] == "feeder_conn"].plot(ax=ax, color='black', edgecolor='gray', alpha=0.8)

        cluster_index = provider_to_cluster_id[DEBUG_PROVIDER_ID]
        cluster_consumer_ids = set(clusters[cluster_index]["consumers"].keys())
        cluster_nodes = [n for n in grid_nodes if n["node_id"] in cluster_consumer_ids]
        gpd.GeoDataFrame(cluster_nodes, geometry=[Point(n["coord"]) for n in cluster_nodes], crs=LOCALIZED_CRS).plot(
            ax=ax, color='orange', edgecolor='black', markersize=60)

        fig.savefig(DEBUG_GRID_PATH / "debug_full_network.pdf")
        plt.close(fig)

    if DEBUG_FLAG_CLUSTER:
        # real coords for provider nodes
        vertex_coords: dict[int, tuple] = {v.id: grid_nodes[node_lookup[v.id]]["coord"] for v in network_vertices}

        # cluster nodes: centroid of their consumers
        for cv in cluster_vertices:
            consumer_coords = [
                grid_nodes[node_lookup[cid]]["coord"]
                for cid in clusters[cv.id]["consumers"]
            ]
            cx = sum(c[0] for c in consumer_coords) / len(consumer_coords)
            cy = sum(c[1] for c in consumer_coords) / len(consumer_coords)
            vertex_coords[cv.id] = (cx, cy)

        # source nodes: transformer coord + ~10 m offset in longitude degrees
        for sv in source_vertices:
            transformer_id = source_to_transformer[sv.id]
            tx, ty = grid_nodes[node_lookup[transformer_id]]["coord"]
            vertex_coords[sv.id] = (tx + 0.0001, ty)

        all_vertices = network_vertices + cluster_vertices + source_vertices
        all_edges = network_edges + cluster_edges + source_edges

        nodes_gdf = gpd.GeoDataFrame(
            [{"id": v.id, "name": v.name,
              "type": "source" if v.injection_elec else ("cluster" if v.demand_node else "provider")} for v in
             all_vertices],
            geometry=[Point(vertex_coords[v.id]) for v in all_vertices],
            crs=WGS84_CRS,
        )

        edges_data = [
            {"id": e.id, "geometry": LineString([vertex_coords[e.from_vertex_id], vertex_coords[e.to_vertex_id]])}
            for e in all_edges
            if e.from_vertex_id in vertex_coords and e.to_vertex_id in vertex_coords
        ]
        edges_gdf = gpd.GeoDataFrame(edges_data, geometry="geometry", crs=WGS84_CRS)

        fig_cluster, ax = plt.subplots(figsize=(20, 20))
        edges_gdf.plot(ax=ax, color='deepskyblue', alpha=0.6, linewidth=2, rasterized=False)
        nodes_gdf[nodes_gdf["type"] == "provider"].plot(ax=ax, color='red', markersize=75, alpha=0.8, rasterized=False)
        nodes_gdf[nodes_gdf["type"] == "cluster"].plot(ax=ax, color='orange', markersize=60, alpha=0.8,
                                                       rasterized=False)
        nodes_gdf[nodes_gdf["type"] == "source"].plot(ax=ax, color='green', markersize=120, alpha=0.9, rasterized=False)
        ax.set_axis_off()
        fig_cluster.savefig(DEBUG_GRID_PATH / "debug_cluster.pdf", bbox_inches='tight')
        plt.close(fig_cluster)

    if DEBUG_FLAG_CLUSTER_COST:
        provider_id = DEBUG_PROVIDER_ID
        cluster_id = provider_to_cluster_id[provider_id]
        entry = cluster_retrofit_cost_functions[cluster_id]
        x, y_conspt = entry["raw_conspt"]
        x_load, y_load = entry["raw_load"]
        m_c, a_c = entry["linear_conspt"]
        a2, a1, a0 = entry["quadratic_conspt"]
        exp_a, exp_b = entry["exponential_conspt"]
        pw_x_break_c, pw_m1_c, pw_b_c, pw_m2_c = entry["piecewise_linear_conspt"]
        m_l, a_l = entry["linear_load"]
        pw_x_break_l, pw_m1_l, pw_b_l, pw_m2_l = entry["piecewise_linear_load"]

        node_name = grid_nodes[node_lookup[provider_id]]["name"] or str(provider_id)
        n_buildings = len([
            mb
            for cid in clusters[cluster_id]["consumers"]
            if cid in consumer_node_to_plot
            for mb in merged_by_plot_id.get(plots[consumer_node_to_plot[cid]]["id"], [])
        ])

        x_arr = np.array(x)
        x_fit = np.linspace(x[0], x[-1], 300)

        # consumption fits
        y_c_arr = np.array(y_conspt)
        y_linear_c = m_c * x_fit + a_c
        y_quadratic_c = a2 * x_fit ** 2 + a1 * x_fit + a0
        y_exponential_c = exp_a * np.exp(-exp_b * x_fit)
        y_pw_break_c = pw_m1_c * pw_x_break_c + pw_b_c
        y_piecewise_c = np.where(x_fit <= pw_x_break_c, pw_m1_c * x_fit + pw_b_c,
                                 y_pw_break_c + pw_m2_c * (x_fit - pw_x_break_c))

        # load from full-load hours approximation (Step 9a)
        y_l_arr = np.array(y_load)
        y_linear_l = m_l * x_fit + a_l
        y_pw_break_l = pw_m1_l * pw_x_break_l + pw_b_l
        y_piecewise_l = np.where(x_fit <= pw_x_break_l, pw_m1_l * x_fit + pw_b_l,
                                 y_pw_break_l + pw_m2_l * (x_fit - pw_x_break_l))

        # HP load-based cost curve
        x_hp, y_hp = entry["raw_hp_cost"]
        m_hp, a_hp = entry["linear_hp_cost"]
        pw_x_break_hp, pw_m1_hp, pw_b_hp, pw_m2_hp = entry["piecewise_linear_hp_cost"]
        y_hp_arr = np.array(y_hp)
        y_linear_hp = m_hp * x_fit + a_hp
        y_pw_break_hp = pw_m1_hp * pw_x_break_hp + pw_b_hp
        y_piecewise_hp = np.where(x_fit <= pw_x_break_hp, pw_m1_hp * x_fit + pw_b_hp,
                                  y_pw_break_hp + pw_m2_hp * (x_fit - pw_x_break_hp))

        # DH load-based cost curve
        x_dh, y_dh = entry["raw_dh_cost"]
        m_dh, a_dh = entry["linear_dh_cost"]
        y_dh_arr = np.array(y_dh)
        y_linear_dh = m_dh * x_fit + a_dh

        safe_node_name = node_name.replace("/", "_").replace("\\", "_").replace(" ", "_")

        fig_s1, ax_s1 = plt.subplots(1, 1, figsize=(6, 5))
        ax_s1.plot(x_arr, y_c_arr, marker="o", markersize=6, linewidth=1.5, label="Single measures")
        #ax_s1.plot(x_fit, y_linear_c, linewidth=2, linestyle="--", label="Linear")
        ax_s1.plot(x_fit, y_piecewise_c, linewidth=3, linestyle=(0, (3, 1, 1, 1)), label="Approximation")
        ax_s1.set_xlabel("Cumulative retrofit costs in million €", fontsize=14)
        ax_s1.set_ylabel("Annual heat demand in GWh/a", fontsize=14)
        ax_s1.tick_params(labelsize=14)
        ax_s1.legend()
        ax_s1.grid(True, alpha=0.3)
        fig_s1.tight_layout()
        fig_s1.savefig(DEBUG_GRID_PATH / f"debug_cluster_cost_{safe_node_name}_heat_demand.pdf")
        plt.close(fig_s1)

        fig_s2, ax_s2 = plt.subplots(1, 1, figsize=(6, 5))
        ax_s2.plot(x_arr, y_l_arr, marker="o", markersize=6, linewidth=1.5, color="tab:orange", label="Single measures")
        #ax_s2.plot(x_fit, y_linear_l, linewidth=2, linestyle="--", color="tab:red", label="Linear")
        ax_s2.plot(x_fit, y_piecewise_l, linewidth=3, linestyle=(0, (3, 1, 1, 1)), color="tab:brown", label="Approximation")
        ax_s2.set_xlabel("Cumulative retrofit costs in million €", fontsize=14)
        ax_s2.set_ylabel("Aggregated heat load in MW", fontsize=14)
        ax_s2.tick_params(labelsize=14)
        ax_s2.legend()
        ax_s2.grid(True, alpha=0.3)
        fig_s2.tight_layout()
        fig_s2.savefig(DEBUG_GRID_PATH / f"debug_cluster_cost_{safe_node_name}_peak_load.pdf")
        plt.close(fig_s2)

        fig_s3, ax_s3 = plt.subplots(1, 1, figsize=(6, 5))
        ax_s3.plot(np.array(x_hp), y_hp_arr, marker="o", markersize=6, linewidth=1.5, color="tab:green", label="Single measures")
        ax_s3.plot(x_fit, y_linear_hp, linewidth=3, linestyle="--", color="tab:olive", label="Approximation")
        #ax_s3.plot(x_fit, y_piecewise_hp, linewidth=2, linestyle=(0, (3, 1, 1, 1)), color="tab:cyan", label="Piecewise linear")
        ax_s3.set_xlabel("Cumulative retrofit costs in million €", fontsize=14)
        ax_s3.set_ylabel("HP installation costs in million €", fontsize=14)
        ax_s3.tick_params(labelsize=14)
        ax_s3.legend()
        ax_s3.grid(True, alpha=0.3)
        fig_s3.tight_layout()
        fig_s3.savefig(DEBUG_GRID_PATH / f"debug_cluster_cost_{safe_node_name}_hp_cost.pdf")
        plt.close(fig_s3)

        fig_s4, ax_s4 = plt.subplots(1, 1, figsize=(6, 5))
        ax_s4.plot(np.array(x_dh), y_dh_arr, marker="o", markersize=6, linewidth=1.5, color="tab:cyan", label="Single measures")
        ax_s4.plot(x_fit, y_linear_dh, linewidth=3, linestyle="--", color="tab:blue", label="Approximation")
        ax_s4.set_xlabel("Cumulative retrofit costs in million €", fontsize=14)
        ax_s4.set_ylabel("DH installation costs in million €", fontsize=14)
        ax_s4.tick_params(labelsize=14)
        ax_s4.legend()
        ax_s4.grid(True, alpha=0.3)
        fig_s4.tight_layout()
        fig_s4.savefig(DEBUG_GRID_PATH / f"debug_cluster_cost_{safe_node_name}_dh_cost.pdf")
        plt.close(fig_s4)

        # Minimalist plots with normalized x in [0, 1]
        x_min_c = x[0]
        x_range_c = (x[-1] - x_min_c) or 1.0
        x_min_hp = x_hp[0]
        x_range_hp = (x_hp[-1] - x_min_hp) or 1.0
        x_min_dh = x_dh[0]
        x_range_dh = (x_dh[-1] - x_min_dh) or 1.0
        x_norm_fit = np.linspace(0, 1, 300)
        x_unnorm_c = x_norm_fit * x_range_c + x_min_c
        x_unnorm_hp = x_norm_fit * x_range_hp + x_min_hp
        x_unnorm_dh = x_norm_fit * x_range_dh + x_min_dh

        y_pw_c_min = np.where(x_unnorm_c <= pw_x_break_c, pw_m1_c * x_unnorm_c + pw_b_c,
                              y_pw_break_c + pw_m2_c * (x_unnorm_c - pw_x_break_c))
        y_pw_l_min = np.where(x_unnorm_c <= pw_x_break_l, pw_m1_l * x_unnorm_c + pw_b_l,
                              y_pw_break_l + pw_m2_l * (x_unnorm_c - pw_x_break_l))
        y_lin_hp_min = m_hp * x_unnorm_hp + a_hp
        y_lin_dh_min = m_dh * x_unnorm_dh + a_dh

        x_norm_break_c = (pw_x_break_c - x_min_c) / x_range_c
        x_norm_break_l = (pw_x_break_l - x_min_c) / x_range_c
        fig_m1, ax_m1 = plt.subplots(1, 1, figsize=(4, 3))
        ax_m1.plot(x_norm_fit, y_pw_c_min, linewidth=2, color="tab:blue")
        ax_m1.autoscale()
        y_bot_c, y_top_c = ax_m1.get_ylim()
        y_frac_c = (y_pw_break_c - y_bot_c) / (y_top_c - y_bot_c)
        ax_m1.axvline(x_norm_break_c, ymin=0, ymax=y_frac_c, color='gray', linewidth=0.8, linestyle='--')
        ax_m1.set_xlabel("Retrofit progress", fontsize=12)
        ax_m1.set_ylabel("Annual heat demand", fontsize=12)
        ax_m1.set_xlim(0, 1)
        ax_m1.set_xticks([0, x_norm_break_c, 1])
        ax_m1.set_xticklabels(["$0$", r"$x^\mathrm{rf,brk}$", "$1$"], fontsize=11)
        labels_m1 = ax_m1.get_xticklabels()
        labels_m1[1].set_ha('left')
        labels_m1[1].set_transform(labels_m1[1].get_transform() +
                                   mtransforms.ScaledTranslation(-4 / 72, 0, fig_m1.dpi_scale_trans))
        ax_m1.set_yticks([y_pw_c_min[0]])
        ax_m1.set_yticklabels([r"$Q_i^{\mathrm{h},0}$"], fontsize=11)
        ax_m1.spines["top"].set_visible(False)
        ax_m1.spines["right"].set_visible(False)
        fig_m1.tight_layout()
        fig_m1.savefig(DEBUG_GRID_PATH / f"debug_cluster_cost_{safe_node_name}_heat_demand_minimal.pdf")
        plt.close(fig_m1)

        fig_m2, ax_m2 = plt.subplots(1, 1, figsize=(4, 3))
        ax_m2.plot(x_norm_fit, y_pw_l_min, linewidth=2, color="tab:orange")
        ax_m2.autoscale()
        y_bot_l, y_top_l = ax_m2.get_ylim()
        y_frac_l = (y_pw_break_l - y_bot_l) / (y_top_l - y_bot_l)
        ax_m2.axvline(x_norm_break_l, ymin=0, ymax=y_frac_l, color='gray', linewidth=0.8, linestyle='--')
        ax_m2.set_xlabel("Retrofit progress", fontsize=12)
        ax_m2.set_ylabel("Heat load", fontsize=12)
        ax_m2.set_xlim(0, 1)
        ax_m2.set_xticks([0, x_norm_break_l, 1])
        ax_m2.set_xticklabels(["$0$", r"$x^\mathrm{rf,brk}$", "$1$"], fontsize=11)
        labels_m2 = ax_m2.get_xticklabels()
        labels_m2[1].set_ha('left')
        labels_m2[1].set_transform(labels_m2[1].get_transform() +
                                   mtransforms.ScaledTranslation(-4 / 72, 0, fig_m2.dpi_scale_trans))
        ax_m2.set_yticks([y_pw_l_min[0]])
        ax_m2.set_yticklabels([r"$\frac{Q_i^{\mathrm{h},0}}{\tau_{\mathrm{FLH}}}$"], fontsize=11)
        ax_m2.spines["top"].set_visible(False)
        ax_m2.spines["right"].set_visible(False)
        fig_m2.tight_layout()
        fig_m2.savefig(DEBUG_GRID_PATH / f"debug_cluster_cost_{safe_node_name}_peak_load_minimal.pdf")
        plt.close(fig_m2)

        fig_m3, ax_m3 = plt.subplots(1, 1, figsize=(4, 3))
        ax_m3.plot(x_norm_fit, y_lin_hp_min, linewidth=2, color="tab:green")
        ax_m3.set_xlabel("Retrofit progress", fontsize=12)
        ax_m3.set_ylabel("HP installation costs", fontsize=12)
        ax_m3.set_xlim(0, 1)
        ax_m3.set_xticks([0, 1])
        ax_m3.set_xticklabels(["$0$", "$1$"], fontsize=11)
        ax_m3.set_yticks([y_lin_hp_min[0]])
        ax_m3.set_yticklabels([r"$C_i^{\mathrm{HP},0}$"], fontsize=11)
        ax_m3.spines["top"].set_visible(False)
        ax_m3.spines["right"].set_visible(False)
        fig_m3.tight_layout()
        fig_m3.savefig(DEBUG_GRID_PATH / f"debug_cluster_cost_{safe_node_name}_hp_cost_minimal.pdf")
        plt.close(fig_m3)

        fig_m4, ax_m4 = plt.subplots(1, 1, figsize=(4, 3))
        ax_m4.plot(x_norm_fit, y_lin_dh_min, linewidth=2, color="tab:cyan")
        ax_m4.set_xlabel("Retrofit progress", fontsize=12)
        ax_m4.set_ylabel("DH installation costs", fontsize=12)
        ax_m4.set_xlim(0, 1)
        ax_m4.set_xticks([0, 1])
        ax_m4.set_xticklabels(["$0$", "$1$"], fontsize=11)
        ax_m4.set_yticks([y_lin_dh_min[0]])
        ax_m4.set_yticklabels([r"$C_i^{\mathrm{DH},0}$"], fontsize=11)
        ax_m4.spines["top"].set_visible(False)
        ax_m4.spines["right"].set_visible(False)
        fig_m4.tight_layout()
        fig_m4.savefig(DEBUG_GRID_PATH / f"debug_cluster_cost_{safe_node_name}_dh_cost_minimal.pdf")
        plt.close(fig_m4)

    grid_network = InputGridNetwork(
        id=0,
        name=None,
        vertices=network_vertices + cluster_vertices + source_vertices,
        edges=network_edges + cluster_edges + source_edges,
    )

    return grid_network, clusters, cluster_retrofit_cost_functions, source_to_transformer, provider_reachability
