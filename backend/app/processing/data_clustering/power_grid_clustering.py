from collections import deque, defaultdict
from pathlib import Path
from typing import Deque

import geopandas as gpd
from matplotlib import pyplot as plt
from shapely import LineString

from app.config.base_paths import CACHE_PATH
from app.processing.caching.cache_helper import validate_cache, read_cached_files, write_cached_files, \
    save_cache_hash, dev_invalidate_cache_from_meta_file
from app.processing.data_clustering.cluster_types import ClusterId_int, Cluster
from app.processing.data_matching.plots.cleaned_building_types import CleanPlotData
from app.processing.data_parsing.grid.grid_geometry_categorization_helper import get_node_pair
from app.processing.data_parsing.grid.grid_parser import FILE_NAME_LOCAL_GRID_EDGES, FILE_NAME_LOCAL_GRID_NODES
from app.processing.data_parsing.grid.grid_types.graph_types import EdgeId_int, NodeAdjacencyMap, NodePairIds, GridEdge, \
    NodePairToEdgeMapType, NodeId_int, NodeToCoordMap, GridNode
from app.processing.graph_config import LV_TRANSFORMER_KEY, LV_DISTRIBUTION_KEY, LV_CONSUMER_KEY, LV_JUNCTION_KEY

# Debug
DEBUG_FLAG: bool = False

CACHE_NAME = "clustered_grid_data"
FILE_NAME_ABSTRACT_CLUSTER = 'cluster'


def create_clustered_graph(
        houses: list[CleanPlotData],
        grid_nodes: list[GridNode],
        grid_edges: list[GridEdge]
) -> list[Cluster]:
    # extract important node ids for traversal
    node_type_dict: dict[str, set[NodeId_int]] = defaultdict(set)
    node_to_coord: NodeToCoordMap = {}

    for node in grid_nodes:
        node_type_dict[node.type].add(node.node_id)
        node_to_coord[node.node_id] = (node["geometry"].x, node["geometry"].y)

    # create a full set of provider ids, '|' is the union operator for sets, like '+' would be for lists to concat
    provider_ids = node_type_dict[LV_TRANSFORMER_KEY] | node_type_dict[LV_DISTRIBUTION_KEY]
    consumer_ids = node_type_dict[LV_CONSUMER_KEY]
    junction_ids = node_type_dict[LV_JUNCTION_KEY]

    # Build adjacency list: node_id -> set(neighbors)
    adj: NodeAdjacencyMap = defaultdict(set)
    node_pair_to_edge_map: NodePairToEdgeMapType = {}

    for row in grid_edges:
        a, b = row["node_ids"]
        adj[a].add(b)
        adj[b].add(a)

        node_pair: NodePairIds = get_node_pair(a, b)  # get a sorted pair of nodes so the key is unique and stable
        node_pair_to_edge_map[node_pair] = row["edge_id"]

    sub_components = []
    assigned_edges: set[EdgeId_int] = set()

    for landmark in sorted(provider_ids):
        for curr_start in sorted(adj[landmark]):

            start_pair = get_node_pair(landmark, curr_start)
            start_edge_id = node_pair_to_edge_map[start_pair]

            if start_edge_id in assigned_edges:
                continue  # that corridor already belongs to some other sub_graph

            # Start a new sub_graph seeded by this specific edge
            curr_endpoints: set[NodeId_int] = {landmark}
            curr_node_ids: set[NodeId_int] = set(curr_endpoints)
            curr_edge_ids: set[EdgeId_int] = set()

            # now start actually traversing the sub_graph with a "DFS" traversal (not strictly correct as we allow cycles)
            queue: Deque[tuple[NodeId_int, NodeId_int]] = deque(
                [(landmark, curr_start)])  # we take two ids so we know where we came from

            while queue:
                prev_node_id, curr_node_id = queue.pop()

                # get the edge_id that lead to this curr_node_id and append it
                curr_node_pair = get_node_pair(prev_node_id, curr_node_id)
                new_edge_id = node_pair_to_edge_map[curr_node_pair]

                if new_edge_id in assigned_edges:
                    continue  # edge is already claimed, so nothing new to traverse for us
                    # this either happens in the beginning when we start from a landmark, or when we are in a cycle!

                # since we can go further, we add the new node id and claim the edge as ours
                curr_node_ids.add(curr_node_id)
                curr_edge_ids.add(new_edge_id)
                assigned_edges.add(new_edge_id)

                # check if we hit another landmark/ provider
                if curr_node_id in provider_ids:
                    curr_endpoints.add(curr_node_id)  # even if it's our starting landmark, we hit a boundary...
                    continue  # ...thus we stop here and go no further

                # add current neighbors to the queue for further traversal
                queue.extend([(curr_node_id, neighbour_id) for neighbour_id in adj[curr_node_id]])
                # we use 'extend' since we add a whole list of entries to the queue, not just one!

            # queue is empty, so now we have our new sub_graph
            sub_components.append({
                "endpoints": curr_endpoints,
                "node_ids": curr_node_ids,
                "edge_ids": curr_edge_ids,
            })

    assert len(assigned_edges) == len(
        grid_edges), f"Didn't use all edges in the graph! {len(assigned_edges)} / {len(grid_edges)}"

    # TODO: use BFS to give each edge in a sub_graph a "direction" to its parent(s), plural as we might have multiple providers
    #  since this is geographic data and we simplified lines, we can't assume that minimizing hop distance is already optimal.
    #  wait for data on the breakers!!!

    tmp = defaultdict(lambda: {
        "edge_ids": set(),
        "node_ids": set(),
        "endpoints": None,
        "sub_component_num": 0
    })

    single_provider_endpoints: set[NodeId_int] = set()
    provider_endpoints_from_groups: set[NodeId_int] = set()

    for sub_comp in sub_components:
        provider_endpoints = frozenset(sub_comp["endpoints"] & provider_ids)

        # get the default dictionary under the given key (=all the endpoint ids as a set, so order doesn't matter)
        bucket = tmp[provider_endpoints]

        # since we default filled, we can always go straight towards merging the current values with wahts already there
        bucket["edge_ids"] |= sub_comp["edge_ids"]
        bucket["node_ids"] |= sub_comp["node_ids"]
        bucket["endpoints"] = provider_endpoints
        bucket["sub_component_num"] += 1

        # additional tracking of providers
        if len(provider_endpoints) == 1:
            single_provider_endpoints |= provider_endpoints
        else:
            provider_endpoints_from_groups |= provider_endpoints

    # some single providers don't have their own subgraph so we filter for them here and later add an empty cluster for them
    # print(sorted(list(single_provider_endpoints)))
    # print(sorted(list(provider_endpoints_from_groups)))
    missing_single_clusters = provider_endpoints_from_groups - single_provider_endpoints  # this is a difference from a to b
    # print(sorted(list(missing_single_clusters)))

    new_abstract_groups: list[Cluster] = []

    # Add missing empty clusters (mostly trafos that don't feed any houses directly!)
    for node_id in missing_single_clusters:
        new_cluster_id: ClusterId_int = ClusterId_int(len(new_abstract_groups))

        # create empty edge
        new_cluster: Cluster = {
            "id": new_cluster_id,
            "name": grid_nodes.loc[node_id]["name"],
            "providers": [node_id],
            "consumers": [],
            "trans_nodes": [],
            "house_edges": [],
            "feeder_edges": [],
            "sub_comp_num": 0
        }

        new_abstract_groups.append(new_cluster)

    from typing import Tuple, Union

    def centroid_coord(coord_list: list[Tuple[float, float]]) -> Union[Tuple[float, float], list]:
        if not coord_list:
            return []

        x_sum = sum(x for x, _ in coord_list)
        y_sum = sum(y for _, y in coord_list)
        n = len(coord_list)

        return x_sum / n, y_sum / n

    # get more comprehensive cluster information via sub graph
    new_render_edges = []

    # now flatten to a list
    sub_graphs = list(tmp.values())

    for sub_graph in sub_graphs:

        start_points: set[NodeId_int] = consumer_ids & sub_graph["node_ids"]  # set intersection
        stop_points: set[NodeId_int] = provider_ids | junction_ids | start_points
        house_edges: set[EdgeId_int] = set()

        transition_points: set[NodeId_int] = set()

        # naive BFS traversal with starts and landmarks as stops, as we use junctions as stops there are never any cycles
        for start_id in start_points:
            visited: set[NodeId_int] = set()
            queue: Deque[NodeId_int] = deque()
            queue.append(start_id)

            while queue:
                curr_node_id = queue.popleft()
                if curr_node_id in stop_points and curr_node_id != start_id:
                    transition_points.add(curr_node_id)
                    continue

                neighbours = adj[curr_node_id]

                for neighbor_id in neighbours:
                    if neighbor_id in visited:
                        continue  # don't walk back

                    edge_key: NodePairIds = get_node_pair(curr_node_id, neighbor_id)
                    edge_id = node_pair_to_edge_map[edge_key]
                    house_edges.add(edge_id)

                    # prepare next iteration
                    queue.append(neighbor_id)
                    visited.add(curr_node_id)

        feeder_edges: set[EdgeId_int] = sub_graph["edge_ids"] - house_edges
        # print(house_edges, feeder_edges)

        new_cluster_id: ClusterId_int = ClusterId_int(len(new_abstract_groups))

        new_cluster: Cluster = {
            "id": new_cluster_id,
            "name": ('<=>').join(sorted([grid_nodes.loc[node_id]["name"] for node_id in sub_graph["endpoints"]])),
            "providers": list(sub_graph["endpoints"]),
            "consumers": list(start_points),
            "trans_nodes": list(transition_points),
            "house_edges": list(house_edges),
            "feeder_edges": list(feeder_edges),
            "sub_comp_num": int(sub_graph["sub_component_num"])
        }

        new_abstract_groups.append(new_cluster)

        # if there are two or more endpoints here we get a hyperedge, which consists of the aggregate of all the feeder edges in this subgraph
        # really make hyperedges which aggregate all the edges, don't split here. if the model needs a regular graph, the let the OPT container split it, here we don't throw away

        # This is purely for visuals
        transition_point_coords = [node_to_coord[a] for a in transition_points]

        aggregated_junction = centroid_coord(transition_point_coords)
        # print(aggregated_junction)

        idx = 0
        endpoint_list: list[NodeId_int] = list(sub_graph["endpoints"])

        # create new abstract edges:
        for end_id in endpoint_list:

            if not aggregated_junction:
                # we have no junction in between so we connect directly to the houses
                for house_node in start_points:
                    new_render_edges.append({
                        "new_id": idx,
                        "geometry": LineString([node_to_coord[a] for a in [house_node, end_id]]),
                        "type": "house_conn"
                    })
                    idx += 1

                # if we have no junction, the endpoints are not connected via it, so we add them separately
                for end_id_2 in endpoint_list[1:]:
                    new_render_edges.append({
                        "new_id": idx,
                        "geometry": LineString([node_to_coord[a] for a in [end_id, end_id_2]]),
                        "type": "feeder_conn"
                    })
                    idx += 1


            else:
                # create connection to junction from end_id
                new_render_edges.append({
                    "new_id": idx,
                    "geometry": LineString([aggregated_junction, node_to_coord[end_id]]),
                    "type": "feeder_conn"
                })
                idx += 1

        if aggregated_junction:
            for house_node in start_points:
                new_render_edges.append({
                    "new_id": idx,
                    "geometry": LineString([aggregated_junction, node_to_coord[house_node]]),
                    "type": "house_conn"
                })
                idx += 1

    # for row in new_abstract_groups:
    #    print(row)
    edge_gdf = gpd.GeoDataFrame(new_render_edges, geometry="geometry", crs=grid_nodes.crs)

    if DEBUG_FLAG:
        print("plotting...     \n\n\nThis might take a while...")

        fig, ax = plt.subplots(figsize=(100, 100))
        # Background
        # plots[plots['has_housing']].plot(ax=ax, color='lightblue', edgecolor='gray', alpha=0.2)
        houses.plot(ax=ax, color='green', edgecolor='gray', alpha=0.2)

        # highlight important nodes
        grid_nodes.loc[list(provider_ids)].plot(ax=ax, color='red', edgecolor='gray', alpha=0.8, markersize=50)
        grid_nodes.loc[list(consumer_ids)].plot(ax=ax, color='violet', edgecolor='gray', alpha=0.8, markersize=50)

        edge_gdf[edge_gdf["type"] == "house_conn"].plot(ax=ax, color='red', edgecolor='gray', alpha=0.4)
        edge_gdf[edge_gdf["type"] == "feeder_conn"].plot(ax=ax, color='black', edgecolor='gray', alpha=0.8)

        fig.show()

    return new_abstract_groups


def load_cluster_data(
        plots: list[CleanPlotData],
        grid_nodes: list[GridNode],
        grid_edges: list[GridEdge]
):
    # As this is not from a raw data source, we set the input to the cached files from the grid, BUT we don't read them.
    # We use them to verify our cache, the grid data comes from the parameter/ data store at this point in time.
    raw_file_names: list[Path] = []
    raw_file_idents = [FILE_NAME_LOCAL_GRID_NODES, FILE_NAME_LOCAL_GRID_EDGES]
    raw_data_path = CACHE_PATH

    # extensions in order of preference
    exts = [".parquet", ".csv", ".json", ".json.gz"]

    for name in raw_file_idents:
        for ext in exts:
            candidate = CACHE_PATH / f"{name}{ext}"
            if candidate.exists():
                raw_file_names.append(candidate)
                break
        else:
            raise FileNotFoundError(f"No cached file found for '{name}'")

    cache_file_names: list[str] = [FILE_NAME_ABSTRACT_CLUSTER]

    # verify cache integrity and only load it when it's valid!
    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME, raw_data_path, raw_file_names, cache_file_names)
    if is_valid:
        cached_data = read_cached_files(cache_file_names)

        curr_clusters = cached_data[FILE_NAME_ABSTRACT_CLUSTER]
    else:
        curr_clusters = create_clustered_graph(plots, grid_nodes, grid_edges)

        # Store to cache
        write_cached_files({
            FILE_NAME_ABSTRACT_CLUSTER: curr_clusters,
        })

        # only after storing the newly processed file do we set the cache flag file for future runs
        save_cache_hash(CACHE_NAME, new_hash, new_meta)

    return curr_clusters


if __name__ == "__main__":
    import time
    from app.processing.store.data_store import get_data_store, DataStore

    DEBUG_FLAG = True

    # prepare plot data s we can debug with a background map
    data_store: DataStore = get_data_store()
    data_store.load_all()

    curr_plots: list[CleanPlotData] = data_store.clean_plot_data
    curr_grid_nodes: list[GridNode] = data_store.grid_nodes
    curr_grid_edges: list[GridEdge] = data_store.grid_edges

    dev_invalidate_cache_from_meta_file(CACHE_NAME)

    start = time.time()
    load_cluster_data(curr_plots, curr_grid_nodes, curr_grid_edges)
    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
