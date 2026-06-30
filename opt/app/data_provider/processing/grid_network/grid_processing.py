
from matplotlib import pyplot as plt
from app.config.base_paths import DOCS_INT_PATH
import geopandas as gpd
from shapely import Point
from shapely.geometry import shape
from shapely.geometry.linestring import LineString
import numpy as np

from app.data_models.back_end_model_data import GridNode, GridEdge, CableTypeLookup, CleanPlotData, LOCALIZED_CRS, \
    WGS84_CRS, EdgeId_int, LV_TRANSFORMER_KEY

from app.data_models.back_end_model_data import NodeId_int
from app.data_models.input_grid_model import InputGridNetwork, InputNetworkEdge, InputNetworkVertex
from app.data_models.retrofit_model import RetrofitRawCostFunction, InputHouseData
from app.data_provider.processing.grid_network.grid_clustering import get_reachability_clustering, get_nearest_provider_clustering
from app.data_provider.processing.grid_network.retrofit_costs_cluster import build_all_cluster_retrofit_cost_functions
from app.data_provider.processing.grid_network.grid_filtering import filter_grid
from app.data_provider.processing.processing_types import MultiReachabilityMap, ClusterType, MergedBuildingData, ClusterRetrofitCostFunctionMap
from app.data_provider.processing.processing_constants.network_constants import NETWORK_EDGE_DEFAULTS, NETWORK_VERTEX_DEFAULTS, SOURCE_VERTEX_DEFAULTS, SOURCE_EDGE_DEFAULTS, KWH_TO_GWH, GWH_TO_MWH, FULL_LOAD_HOURS_HEAT, SIMULTANEITY_FACTOR

# Debug
DEBUG_FLAG_FULL_NETWORK: bool = False
DEBUG_FLAG_CLUSTER: bool = False
DEBUG_FLAG_CLUSTER_COST: bool = False
DEBUG_PROVIDER_ID: int = 100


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

            length_km = (total_length_m / max(parallel_elec, 1)) / 1000 if total_length_m > 0 else NETWORK_EDGE_DEFAULTS["length_km"]
            ohm_per_km = weighted_resistance / total_length_m if total_length_m > 0 else NETWORK_EDGE_DEFAULTS["ohm_per_km"]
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
) -> list[InputNetworkVertex]:
    vertices: list[InputNetworkVertex] = []

    for provider_id in provider_node_ids:
        node = grid_nodes[node_lookup[provider_id]]

        vertices.append(InputNetworkVertex(
            id=provider_id,
            name=node["name"],
            **NETWORK_VERTEX_DEFAULTS,
        ))

    return vertices


def build_cluster_vertices(
    clusters: ClusterType,
    grid_nodes: list[GridNode],
    node_lookup: dict[NodeId_int, int],
    start_id: int,
    plots: list[CleanPlotData],
    merged_by_plot_id: dict[int, list[MergedBuildingData]],
    retrofit_costs_by_id: dict[int, RetrofitRawCostFunction],
    cluster_retrofit_cost_functions: dict,
    input_houses_by_id: dict[int, InputHouseData],
) -> tuple[list[InputNetworkVertex], dict[int, NodeId_int], int]:
    vertices: list[InputNetworkVertex] = []
    cluster_to_provider: dict[int, NodeId_int] = {}
    next_id = start_id

    for provider_id, cluster in clusters.items():
        if not cluster["plot_ids"]:
            continue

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

        cost_fn = cluster_retrofit_cost_functions.get(provider_id)
        retrofit_x_max = cost_fn["raw_conspt"][0][-1] if cost_fn else 0.0
        retrofit_fix_cost_total = cost_fn["fix_cost_total"] if cost_fn else 0.0
        retrofit_cost_fn_linear = cost_fn["linear_conspt"] if cost_fn else (0.0, conspt_h)
        retrofit_cost_fn_piecewise = cost_fn["piecewise_linear_conspt"] if cost_fn else (0.0, 0.0, conspt_h, 0.0)
        retrofit_cost_fn_linear_load = cost_fn["linear_load"] if cost_fn else (0.0, load_h_mw)
        retrofit_cost_fn_piecewise_load = cost_fn["piecewise_linear_load"] if cost_fn else (0.0, 0.0, load_h_mw, 0.0)
        dh_cost_total = cost_fn["dh_cost_total"] if cost_fn else 0.0
        hp_fix_cost_total = cost_fn["hp_fix_cost_total"] if cost_fn else 0.0
        hp_cost_fn_linear = cost_fn["linear_hp_cost"] if cost_fn else (0.0, 0.0)
        hp_cost_fn_piecewise = cost_fn["piecewise_linear_hp_cost"] if cost_fn else (0.0, 0.0, 0.0, 0.0)

        vertices.append(InputNetworkVertex(
            id=next_id,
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
                "dh_cost_total": dh_cost_total,
                "hp_fix_cost_total": hp_fix_cost_total,
                "hp_cost_fn_linear": hp_cost_fn_linear,
                "hp_cost_fn_piecewise": hp_cost_fn_piecewise,
            }
        ))
        cluster_to_provider[next_id] = provider_id
        next_id += 1

    return vertices, cluster_to_provider, next_id


def build_cluster_edges(
    cluster_to_provider: dict[int, NodeId_int],
    clusters: ClusterType,
    edge_length: dict[EdgeId_int, float],
    grid_edge_dict: dict[EdgeId_int, GridEdge],
    cable_lookup: CableTypeLookup,
    start_edge_id: int,
) -> list[InputNetworkEdge]:
    edges: list[InputNetworkEdge] = []

    for edge_id, (cluster_id, provider_id) in enumerate(cluster_to_provider.items(), start=start_edge_id):
        cluster_consumers = clusters[provider_id]["consumers"]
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

        length_km = (total_length_m / max(n_consumers, 1)) / 1000 if total_length_m > 0 else NETWORK_EDGE_DEFAULTS["length_km"]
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
) -> tuple[InputGridNetwork, ClusterType, ClusterRetrofitCostFunctionMap, dict[int, int]]:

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

    grid_edge_dict: dict[EdgeId_int, GridEdge] = {edge["edge_id"]: edge for edge in grid_edges if edge["edge_id"] in curr_edge_ids}


    # clusters = get_reachability_clustering(consumer_reachability, provider_node_ids, grid_edge_dict)
    clusters = get_nearest_provider_clustering(
        consumer_reachability, provider_node_ids, grid_edge_dict,
        consumer_node_to_plot, plot_to_consumer_node,
    )

    network_edges = build_network_edges(provider_reachability, edge_length, grid_edge_dict, cable_lookup)
    # parallel_provider_edges = [(e.from_vertex_id, e.to_vertex_id, e.parallel_elec) for e in network_edges if e.parallel_elec > 1]
    # print(f"[process_grid] Provider pairs with parallel_elec > 1: {len(parallel_provider_edges)}")
    # for a, b, p in sorted(parallel_provider_edges, key=lambda x: -x[2]):
    #     name_a = grid_nodes[node_lookup[a]]["name"] or str(a)
    #     name_b = grid_nodes[node_lookup[b]]["name"] or str(b)
    #     print(f"  {name_a} (id={a}) <-> {name_b} (id={b}): parallel_elec={p}")

    network_vertices = build_network_vertices(provider_node_ids, grid_nodes, node_lookup)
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

    start_id = max(node["node_id"] for node in grid_nodes) + 1
    cluster_vertices, cluster_to_provider, next_id = build_cluster_vertices(
        clusters, grid_nodes, node_lookup, start_id,
        plots, merged_by_plot_id, retrofit_costs_by_id,
        cluster_retrofit_cost_functions,
        input_houses_by_id,
    )
    # print(f"Built {len(cluster_vertices)} cluster vertices")
    # print(cluster_vertices[0] if cluster_vertices else "No cluster vertices built")
    providers_without_cluster = set(clusters.keys()) - set(cluster_to_provider.values())
    for pid in providers_without_cluster:
        node = grid_nodes[node_lookup[pid]]
        print(f"Provider without cluster: {node['name'] or pid} (id={pid})")

    cluster_edges = build_cluster_edges(
        cluster_to_provider, clusters, edge_length, grid_edge_dict, cable_lookup, len(network_edges)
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

    if DEBUG_FLAG_FULL_NETWORK:

        #filtered_plots = [plot for plot in plots if plot["house_buildings"]]
        #filtered_plots = [plot for plot in plots if plot["id"] in plot_to_special_node.keys()]
        filtered_plots = [plot for plot in plots if plot["id"] in not_connected_plots]
        plots_gdf = gpd.GeoDataFrame(
            filtered_plots,
            geometry=[shape(plot["model"]) for plot in filtered_plots],
            crs=WGS84_CRS
        )

        consumer_nodes = [node for node in grid_nodes if node["node_id"] in consumer_node_ids]
        #print(consumer_nodes)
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
            a,b = edge["node_ids"]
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
        #plots_gdf.plot(ax=ax, color='aquamarine', edgecolor='gray', alpha=0.2)

        # highlight important nodes
        provider_nodes_gdf.plot(ax=ax, color='red', edgecolor='gray', alpha=0.8, markersize=50)
        consumer_nodes_gdf.plot(ax=ax, color='blue', edgecolor='gray', alpha=0.8, markersize=20)

        edges_gdf.plot(ax=ax, color='deepskyblue', edgecolor='grey', alpha=0.4)
        # edge_gdf[edge_gdf["type"] == "feeder_conn"].plot(ax=ax, color='black', edgecolor='gray', alpha=0.8)

        cluster_index = DEBUG_PROVIDER_ID
        cluster_consumer_ids = set(clusters[cluster_index]["consumers"].keys())
        cluster_nodes = [n for n in grid_nodes if n["node_id"] in cluster_consumer_ids]
        gpd.GeoDataFrame(cluster_nodes, geometry=[Point(n["coord"]) for n in cluster_nodes], crs=LOCALIZED_CRS).plot(ax=ax, color='orange', edgecolor='black', markersize=60)

        fig.savefig(DOCS_INT_PATH / "debug_full_network.pdf")
        plt.close(fig)

    if DEBUG_FLAG_CLUSTER:
        # real coords for provider nodes
        vertex_coords: dict[int, tuple] = {v.id: grid_nodes[node_lookup[v.id]]["coord"] for v in network_vertices}

        # cluster nodes: centroid of their consumers
        for cv in cluster_vertices:
            provider_id = cluster_to_provider[cv.id]
            consumer_coords = [
                grid_nodes[node_lookup[cid]]["coord"]
                for cid in clusters[provider_id]["consumers"]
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
            [{"id": v.id, "name": v.name, "type": "source" if v.injection_elec else ("cluster" if v.demand_node else "provider")} for v in all_vertices],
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
        nodes_gdf[nodes_gdf["type"] == "cluster"].plot(ax=ax, color='orange', markersize=60, alpha=0.8, rasterized=False)
        nodes_gdf[nodes_gdf["type"] == "source"].plot(ax=ax, color='green', markersize=120, alpha=0.9, rasterized=False)
        debug_cluster_id = next((vid for vid, pid in cluster_to_provider.items() if pid == DEBUG_PROVIDER_ID), None)
        if debug_cluster_id is not None:
            dx, dy = vertex_coords[debug_cluster_id]
            ax.plot(dx, dy, marker='*', color='orange', markersize=20, zorder=0)
        ax.set_axis_off()
        fig_cluster.savefig(DOCS_INT_PATH / "debug_cluster.pdf", bbox_inches='tight')
        plt.close(fig_cluster)

    if DEBUG_FLAG_CLUSTER_COST:
        provider_id = DEBUG_PROVIDER_ID
        entry = cluster_retrofit_cost_functions[provider_id]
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
            for cid in clusters[provider_id]["consumers"]
            if cid in consumer_node_to_plot
            for mb in merged_by_plot_id.get(plots[consumer_node_to_plot[cid]]["id"], [])
        ])

        x_arr = np.array(x)
        x_fit = np.linspace(x[0], x[-1], 300)

        # consumption fits
        y_c_arr = np.array(y_conspt)
        y_linear_c = m_c * x_fit + a_c
        y_quadratic_c = a2 * x_fit**2 + a1 * x_fit + a0
        y_exponential_c = exp_a * np.exp(-exp_b * x_fit)
        y_pw_break_c = pw_m1_c * pw_x_break_c + pw_b_c
        y_piecewise_c = np.where(x_fit <= pw_x_break_c, pw_m1_c * x_fit + pw_b_c, y_pw_break_c + pw_m2_c * (x_fit - pw_x_break_c))

        # load from full-load hours approximation (Step 9a)
        y_l_arr = np.array(y_load)
        y_linear_l = m_l * x_fit + a_l
        y_pw_break_l = pw_m1_l * pw_x_break_l + pw_b_l
        y_piecewise_l = np.where(x_fit <= pw_x_break_l, pw_m1_l * x_fit + pw_b_l, y_pw_break_l + pw_m2_l * (x_fit - pw_x_break_l))

        # HP load-based cost curve
        x_hp, y_hp = entry["raw_hp_cost"]
        m_hp, a_hp = entry["linear_hp_cost"]
        pw_x_break_hp, pw_m1_hp, pw_b_hp, pw_m2_hp = entry["piecewise_linear_hp_cost"]
        y_hp_arr = np.array(y_hp)
        y_linear_hp = m_hp * x_fit + a_hp
        y_pw_break_hp = pw_m1_hp * pw_x_break_hp + pw_b_hp
        y_piecewise_hp = np.where(x_fit <= pw_x_break_hp, pw_m1_hp * x_fit + pw_b_hp, y_pw_break_hp + pw_m2_hp * (x_fit - pw_x_break_hp))

        safe_node_name = node_name.replace("/", "_").replace("\\", "_").replace(" ", "_")

        fig_s1, ax_s1 = plt.subplots(1, 1, figsize=(6, 5))
        ax_s1.plot(x_arr, y_c_arr, marker="o", markersize=6, linewidth=1.5, label="Single measures")
        #ax_s1.plot(x_fit, y_linear_c, linewidth=2, linestyle="--", label="Linear")
        ax_s1.plot(x_fit, y_piecewise_c, linewidth=3, linestyle=(0, (3, 1, 1, 1)), label="Piecewise linear")
        ax_s1.axvline(pw_x_break_c, color="gray", linewidth=0.8, linestyle="--", alpha=0.5)
        ax_s1.set_xlabel("Aggregated retrofit costs (€ millions)", fontsize=14)
        ax_s1.set_ylabel("Annual heat demand (GWh)", fontsize=14)
        ax_s1.tick_params(labelsize=14)
        ax_s1.legend()
        ax_s1.grid(True, alpha=0.3)
        fig_s1.tight_layout()
        fig_s1.savefig(DOCS_INT_PATH / f"debug_cluster_cost_{safe_node_name}_heat_demand.pdf")
        plt.close(fig_s1)

        fig_s2, ax_s2 = plt.subplots(1, 1, figsize=(6, 5))
        ax_s2.plot(x_arr, y_l_arr, marker="o", markersize=6, linewidth=1.5, color="tab:orange", label="Single measures")
        #ax_s2.plot(x_fit, y_linear_l, linewidth=2, linestyle="--", color="tab:red", label="Linear")
        ax_s2.plot(x_fit, y_piecewise_l, linewidth=3, linestyle=(0, (3, 1, 1, 1)), color="tab:brown", label="Piecewise linear")
        ax_s2.axvline(pw_x_break_l, color="gray", linewidth=0.8, linestyle="--", alpha=0.5)
        ax_s2.set_xlabel("Aggregated retrofit costs (€ millions)", fontsize=14)
        ax_s2.set_ylabel("Peak heating load (MW)", fontsize=14)
        ax_s2.tick_params(labelsize=14)
        ax_s2.legend()
        ax_s2.grid(True, alpha=0.3)
        fig_s2.tight_layout()
        fig_s2.savefig(DOCS_INT_PATH / f"debug_cluster_cost_{safe_node_name}_peak_load.pdf")
        plt.close(fig_s2)

        fig_s3, ax_s3 = plt.subplots(1, 1, figsize=(6, 5))
        ax_s3.plot(np.array(x_hp), y_hp_arr, marker="o", markersize=6, linewidth=1.5, color="tab:green", label="Single measures")
        ax_s3.plot(x_fit, y_linear_hp, linewidth=3, linestyle="--", color="tab:olive", label="Linear")
        #ax_s3.plot(x_fit, y_piecewise_hp, linewidth=2, linestyle=(0, (3, 1, 1, 1)), color="tab:cyan", label="Piecewise linear")
        #ax_s3.axvline(pw_x_break_hp, color="gray", linewidth=0.8, linestyle="--", alpha=0.5)
        ax_s3.set_xlabel("Aggregated retrofit costs (€ millions)", fontsize=14)
        ax_s3.set_ylabel("Heat pump installation costs (€ millions)", fontsize=14)
        ax_s3.tick_params(labelsize=14)
        ax_s3.legend()
        ax_s3.grid(True, alpha=0.3)
        fig_s3.tight_layout()
        fig_s3.savefig(DOCS_INT_PATH / f"debug_cluster_cost_{safe_node_name}_hp_cost.pdf")
        plt.close(fig_s3)

    grid_network = InputGridNetwork(
        id=0,
        name=None,
        vertices=network_vertices + cluster_vertices + source_vertices,
        edges=network_edges + cluster_edges + source_edges,
    )

    # remap cluster_cost_functions from provider_id keys to cluster vertex IDs
    # so callers can look up by OutputNetworkVertex.id directly
    cluster_cost_functions_by_vertex: ClusterRetrofitCostFunctionMap = {
        vertex_id: cluster_retrofit_cost_functions[provider_id]
        for vertex_id, provider_id in cluster_to_provider.items()
        if provider_id in cluster_retrofit_cost_functions
    }

    return grid_network, clusters, cluster_cost_functions_by_vertex, source_to_transformer




