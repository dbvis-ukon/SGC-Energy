from collections import deque, defaultdict
from typing import TypedDict

import geopandas as gpd
from geopandas.sindex import SpatialIndex
from shapely import Point
from shapely.geometry import shape

from app.data_models.back_end_model_data import GridNode, NodeId_int, CleanPlotData, EdgeId_int, GridEdge, WGS84_CRS, \
    LV_CONSUMER_KEY, LV_TRANSFORMER_KEY, LV_DISTRIBUTION_KEY
from app.data_provider.processing.processing_types import MultiReachabilityMap, ConnectionInfo, ConsumerReachabilityMap, ConsumerConnectionInfo


def is_node_in_plots(
        node: GridNode,
        plot_sindex: SpatialIndex,
        plots: list[CleanPlotData],
        plot_to_special_node: dict[int, list[NodeId_int]]
) -> bool:
    # check if the consumer maps to any of our plots

    curr_point = Point(node["coord"])
    #print(curr_point)
    plot_candidates = plot_sindex.query(curr_point, predicate="within")

    if len(plot_candidates) == 0:
        #print("No plot found")
        return False
    else:
        if len(plot_candidates) > 1:
            print("Point on boundary of multiple plots")
            # might need to handle that, but the point is still valid

        # if any of the plots has any housing
        has_housing: bool = False
        for plot_id in plot_candidates:

            if len(plots[plot_id]["house_buildings"]) > 0 or len(plots[plot_id]["auxiliary_buildings"]) > 0:
                has_housing = True
                plot_to_special_node[plot_id].append(node["node_id"])

        return has_housing


def build_reachability_map(
    adj: dict[NodeId_int, dict[NodeId_int, EdgeId_int]],
    start_node_ids: set[NodeId_int],
    end_node_ids: set[NodeId_int],
) -> ConsumerReachabilityMap:
    """
    Returns {start_node_id: {end_node_id: ConsumerConnectionInfo}} with the
    edges on the BFS path from start to each end node.
    """
    result: ConsumerReachabilityMap = {}

    for start_id in start_node_ids:
        visited_edges: dict[NodeId_int, set[EdgeId_int]] = {start_id: set()}
        queue = deque([start_id])

        reached_end_ids: dict[NodeId_int, ConsumerConnectionInfo] = {}

        while queue:
            node = queue.popleft()

            if node in end_node_ids and node != start_id:
                reached_end_ids[node] = ConsumerConnectionInfo(edges=visited_edges[node])
                continue  # don't traverse past a provider

            for neighbor, edge_id in adj[node].items():
                if neighbor not in visited_edges:
                    visited_edges[neighbor] = visited_edges[node] | {edge_id}
                    queue.append(neighbor)

        result[start_id] = reached_end_ids

    return result


def build_multi_reachability_map(
    adj: dict[NodeId_int, dict[NodeId_int, tuple[EdgeId_int, int]]],
    start_node_ids: set[NodeId_int],
    end_node_ids: set[NodeId_int],
) -> MultiReachabilityMap:
    """
    Assumes start_node_ids is a subset of end_node_ids, so the termination criteria holds.
    Returns {start_node_id: {end_node_id: ConnectionInfo}} where ConnectionInfo contains
    all edge_ids in the subgraph and the number of parallel cables (parallel_elec).
    parallel_elec is the sum of occurrence values on the first edges of all branches
    from start_node_id that reach end_node_id.
    """
    assert start_node_ids.issubset(end_node_ids), "start_node_ids must be a subset of end_node_ids"
    result: MultiReachabilityMap = {}

    for start_id in start_node_ids:
        reached_ends: dict[NodeId_int, ConnectionInfo] = {}

        for first_neighbor, (first_edge_id, first_occ) in adj[start_id].items():
            if first_neighbor in start_node_ids:
                continue  # handled from the other side

            # if first_occ > 1:
            #     print(f"[reachability] start={start_id}, first_neighbor={first_neighbor}, edge={first_edge_id}, first_occ={first_occ}")

            # BFS from each adjacent branch separately
            visited = {start_id, first_neighbor}
            queue = deque([first_neighbor])
            branch_edges: set[EdgeId_int] = {first_edge_id}

            while queue:
                node = queue.popleft()

                if node in end_node_ids:
                    # Merge this branch's edges and add first_occ to parallel_elec
                    if node not in reached_ends:
                        reached_ends[node] = ConnectionInfo(edges=set(), parallel_elec=0)
                    reached_ends[node]["edges"].update(branch_edges)
                    reached_ends[node]["parallel_elec"] += first_occ
                    continue

                for neighbor, (edge_id, _) in adj[node].items():
                    if neighbor in visited:
                        continue
                    visited.add(neighbor)
                    branch_edges.add(edge_id)

                    if neighbor in end_node_ids:
                        if neighbor in start_node_ids:
                            if neighbor not in reached_ends:
                                reached_ends[neighbor] = ConnectionInfo(edges=set(), parallel_elec=0)
                            reached_ends[neighbor]["edges"].update(branch_edges)
                            reached_ends[neighbor]["parallel_elec"] += first_occ
                            # only add if its between known start nodes, otherwise we add unnecessary connections
                        continue

                    queue.append(neighbor)

        result[start_id] = reached_ends

    return result


def filter_grid(
        grid_nodes: list[GridNode],
        grid_edges: list[GridEdge],
        plots: list[CleanPlotData]
)-> tuple[
    set[NodeId_int],
    set[NodeId_int],
    dict[NodeId_int, int],
    set[EdgeId_int],
    MultiReachabilityMap,
    ConsumerReachabilityMap,
    dict[int, list[NodeId_int]],
    dict[int, int],
    set[int],
    dict[EdgeId_int, float]
]:
    plots_gdf = gpd.GeoDataFrame(
        plots,
        geometry=[shape(plot["model"]) for plot in plots],
        crs=WGS84_CRS
    )
    plot_sindex: SpatialIndex = plots_gdf.sindex
    plot_to_consumer_node: dict[int, list[NodeId_int]] = defaultdict(list)
    consumer_node_to_plot: dict[int, int] = {} # every node is on exactly one plot!

    # Keep in mind we have nodes outside the boundary, as the grid isn't constrained by it.
    # this stems from the fact that cables may lead outside the boundary and come back in to link to a consumer
    # so we cannot generally geo-constraint this

    # lookup helpers
    consumer_node_ids: set[NodeId_int] = set()
    provider_node_ids: set[NodeId_int] = set()

    node_lookup: dict[NodeId_int, int] = {}

    for idx, node in enumerate(grid_nodes):
        node_lookup[node["node_id"]] = idx
        if node["type"] == LV_CONSUMER_KEY and is_node_in_plots(node, plot_sindex, plots, plot_to_consumer_node):
            consumer_node_ids.add(node["node_id"])
        elif node["type"] == LV_TRANSFORMER_KEY or node["type"] == LV_DISTRIBUTION_KEY:
            # print(is_node_in_plots(node, plot_sindex, plots))
            provider_node_ids.add(node["node_id"])


    # create reverse mapping
    for plot_id, consumer_ids in plot_to_consumer_node.items():
        for consumer_id in consumer_ids:
            consumer_node_to_plot[consumer_id] = plot_id



    # these are plots with housing on them, where the cables stop outside or don't even connect at all
    not_connected_plots: set[int] = set([plot["id"] for plot in plots if plot["house_buildings"]]).difference(
        set([plot["id"] for plot in plots if plot["id"] in plot_to_consumer_node.keys()]))
    # we could try to connect them given the next best plots node, but that's a bit risky and imprecise
    # currently this affects 8 plots with a total of 14 house buildings on them
    #for plot_id in not_connected_plots:
        #print(plots[plot_id]["house_buildings"])

    adj: dict[NodeId_int, dict[NodeId_int, EdgeId_int]] = defaultdict(dict)
    adj_occ: dict[NodeId_int, dict[NodeId_int, tuple[EdgeId_int, int]]] = defaultdict(dict)

    for row in grid_edges:
        a, b = row["node_ids"]
        edge_id = row["edge_id"]
        occ = row["occurrence"]
        adj[a][b] = edge_id
        adj[b][a] = edge_id
        adj_occ[a][b] = (edge_id, occ)
        adj_occ[b][a] = (edge_id, occ)

    edge_length: dict[EdgeId_int, float] = {row["edge_id"]: row["length"] for row in grid_edges}
    consumer_reachability = build_reachability_map(adj, consumer_node_ids, provider_node_ids)

    found_providers: set[NodeId_int] = set()
    used_edges: set[EdgeId_int] = set()
    for consumer_id, entry in consumer_reachability.items():
        #print(consumer_id)
        for provider_id, info in entry.items():
            #print(f"\t {grid_nodes[provider_id]["name"] or provider_id}: \t {info['edges']}")
            used_edges.update(info["edges"])
            found_providers.add(provider_id)

    provider_reachability = build_multi_reachability_map(adj_occ, found_providers, provider_node_ids)
    for entry in provider_reachability.values():
        for prov_2_id, info in entry.items():
            used_edges.update(info["edges"])
            found_providers.add(prov_2_id)  # some new providers that add to the topology

    return (found_providers,
            consumer_node_ids,
            node_lookup,
            used_edges,
            provider_reachability,
            consumer_reachability,
            plot_to_consumer_node,
            consumer_node_to_plot,
            not_connected_plots,
            edge_length
            )