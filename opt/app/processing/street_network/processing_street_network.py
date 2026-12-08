import heapq
from collections import defaultdict, deque
from typing import Optional

from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist

from app.data_models.back_end_model_data import BackendSimpleStreetPayload, Coord2D, NodeId_int, EdgeId_int, GridNode, \
    GridEdge, \
    CleanPlotData
from app.data_models.input_grid_model import InputNetworkVertex, InputNetworkEdge, CleanStreetNetwork, CleanStreetNode, \
    CleanStreetEdge
from app.data_models.processing_types import MultiReachabilityMap, ClusterType, MergedBuildingData
from app.config.data_patches import MANUAL_STREET_NETWORK_PATCHES


def match_providers_to_street_network(
        provider_coords: dict[NodeId_int, Coord2D],
        street_network_data: BackendSimpleStreetPayload,
) -> dict[NodeId_int, int]:
    """
    Matches each provider to a distinct street network node that is not a building
    (i.e. not a value in street_network_data["map"]), minimizing total euclidean
    distance so no two providers are matched to the same node.
    Returns a dict provider_id -> matched non-building street node_id.
    """
    building_node_ids = set(street_network_data["map"].values())
    candidate_nodes = [node for node in street_network_data["nodes"] if node["node_id"] not in building_node_ids]
    candidate_ids = [node["node_id"] for node in candidate_nodes]
    candidate_coords = [node["coord"] for node in candidate_nodes]

    provider_ids = list(provider_coords.keys())
    cost_matrix = cdist([provider_coords[pid] for pid in provider_ids], candidate_coords)
    row_indices, col_indices = linear_sum_assignment(cost_matrix)

    return {provider_ids[row]: candidate_ids[col] for row, col in zip(row_indices, col_indices)}


def add_manual_edges(
        street_network_data: BackendSimpleStreetPayload,
        manual_node_pairs: list[tuple[int, int]],
) -> None:
    """
    Patches gaps in the (simplified) street network by inserting edges between node
    pairs that should be connected but aren't, e.g. due to simplification artifacts.
    Mutates street_network_data["edges"] in place.
    """
    next_edge_id = max((edge["edge_id"] for edge in street_network_data["edges"]), default=-1) + 1
    for a, b in manual_node_pairs:
        street_network_data["edges"].append({
            "edge_id": next_edge_id,
            "node_ids": (a, b),
            "type": "manual_patch",
        })
        next_edge_id += 1


def build_street_adjacency(
        street_network_data: BackendSimpleStreetPayload,
) -> tuple[dict[int, dict[int, EdgeId_int]], dict[int, Coord2D]]:
    coord_by_node_id = {node["node_id"]: node["coord"] for node in street_network_data["nodes"]}
    adj: dict[int, dict[int, EdgeId_int]] = defaultdict(dict)
    for edge in street_network_data["edges"]:
        a, b = edge["node_ids"]
        adj[a][b] = edge["edge_id"]
        adj[b][a] = edge["edge_id"]
    return adj, coord_by_node_id


def find_shortest_path(
        start: int,
        end: int,
        adj: dict[int, dict[int, EdgeId_int]],
        coord_by_node_id: dict[int, Coord2D],
) -> Optional[list[int]]:
    """
    Dijkstra shortest path from start to end weighted by euclidean edge length.
    Other providers are not blocked: in the energy network they don't sit on the
    A-C connection at all, they merely happen to project onto the same street node -
    that's a purely geometric coincidence in the simplified street network, not a
    real obstacle, so the true shortest path is used regardless.
    """
    dist: dict[int, float] = {start: 0.0}
    prev: dict[int, Optional[int]] = {start: None}
    heap = [(0.0, start)]
    visited: set[int] = set()

    while heap:
        cost, node = heapq.heappop(heap)
        if node in visited:
            continue
        visited.add(node)
        if node == end:
            break

        for neighbor in adj[node]:
            xa, ya = coord_by_node_id[node]
            xb, yb = coord_by_node_id[neighbor]
            edge_len = ((xa - xb) ** 2 + (ya - yb) ** 2) ** 0.5
            new_cost = cost + edge_len
            if neighbor not in dist or new_cost < dist[neighbor]:
                dist[neighbor] = new_cost
                prev[neighbor] = node
                heapq.heappush(heap, (new_cost, neighbor))

    if end not in dist:
        return None

    path: list[int] = []
    node: Optional[int] = end
    while node is not None:
        path.append(node)
        node = prev.get(node)
    path.reverse()
    return path


def reconstruct_ordered_path(
        start: NodeId_int,
        end: NodeId_int,
        edge_ids: set[EdgeId_int],
        grid_edges_by_id: dict[EdgeId_int, GridEdge],
) -> Optional[list[NodeId_int]]:
    """
    provider_reachability only stores the unordered set of grid edges forming the
    real cable path between two providers (see filter_grid/rebuild_reachability_maps
    in grid_clustering.py). Reconstructs a walkable node sequence via BFS over the
    small subgraph induced by just those edges.
    """
    adj: dict[NodeId_int, set[NodeId_int]] = defaultdict(set)
    for edge_id in edge_ids:
        a, b = grid_edges_by_id[edge_id]["node_ids"]
        adj[a].add(b)
        adj[b].add(a)

    prev: dict[NodeId_int, Optional[NodeId_int]] = {start: None}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        if node == end:
            break
        for neighbor in adj[node]:
            if neighbor not in prev:
                prev[neighbor] = node
                queue.append(neighbor)

    if end not in prev:
        return None

    path: list[NodeId_int] = []
    node: Optional[NodeId_int] = end
    while node is not None:
        path.append(node)
        node = prev[node]
    path.reverse()
    return path


def snap_waypoints_to_street_network(
        waypoint_coords: list[Coord2D],
        street_network_data: BackendSimpleStreetPayload,
) -> list[int]:
    """
    Snaps each waypoint coordinate onto the nearest street network node that isn't a
    building. Unlike match_providers_to_street_network, this isn't a unique assignment:
    several waypoints along a real cable path may legitimately snap to the same street node.
    """
    building_node_ids = set(street_network_data["map"].values())
    candidate_nodes = [node for node in street_network_data["nodes"] if node["node_id"] not in building_node_ids]
    candidate_ids = [node["node_id"] for node in candidate_nodes]
    candidate_coords = [node["coord"] for node in candidate_nodes]

    tree = cKDTree(candidate_coords)
    _, nearest_indices = tree.query(waypoint_coords)
    return [candidate_ids[idx] for idx in nearest_indices]


def match_provider_edges_to_street_network(
        provider_to_street_node: dict[NodeId_int, int],
        provider_edges: list[tuple[int, NodeId_int, NodeId_int]],
        provider_reachability: MultiReachabilityMap,
        grid_nodes: list[GridNode],
        grid_edges: list[GridEdge],
        street_network_data: BackendSimpleStreetPayload,
) -> dict[int, list[EdgeId_int]]:
    """
    For each energy-network edge (identified by its id), takes the real cable route
    from provider_reachability, snaps intermediate grid nodes onto the street network
    as waypoints, and chains shortest-path segments between them.
    Returns network_edge_id -> [street_edge_id, ...] (ordered, may contain duplicates
    if the same street segment is traversed twice in one connection).
    """
    adj, coord_by_node_id = build_street_adjacency(street_network_data)
    grid_coord_by_node_id = {node["node_id"]: node["coord"] for node in grid_nodes}
    grid_edges_by_id = {edge["edge_id"]: edge for edge in grid_edges}

    result: dict[int, list[EdgeId_int]] = {}
    for edge_id, provider_a, provider_b in provider_edges:
        info = provider_reachability.get(provider_a, {}).get(provider_b) \
               or provider_reachability.get(provider_b, {}).get(provider_a)
        if info is None:
            print(f"[street_network] No real connection found for providers {provider_a} and {provider_b}")
            result[edge_id] = []
            continue

        ordered_nodes = reconstruct_ordered_path(provider_a, provider_b, info["edges"], grid_edges_by_id)
        if ordered_nodes is None:
            print(f"[street_network] Could not reconstruct cable path between providers {provider_a} and {provider_b}")
            result[edge_id] = []
            continue

        waypoint_coords = [grid_coord_by_node_id[node_id] for node_id in ordered_nodes]
        snapped_nodes = snap_waypoints_to_street_network(waypoint_coords, street_network_data)

        # pin the ends to the already-assigned unique provider street nodes; only use
        # the real path's intermediate nodes (snapped) to guide the route in between
        street_waypoints = [provider_to_street_node[provider_a]]
        for node_id in snapped_nodes[1:-1]:
            if node_id != street_waypoints[-1]:
                street_waypoints.append(node_id)
        if street_waypoints[-1] != provider_to_street_node[provider_b]:
            street_waypoints.append(provider_to_street_node[provider_b])

        segments: list[EdgeId_int] = []
        for start, end in zip(street_waypoints, street_waypoints[1:]):
            path = find_shortest_path(start, end, adj, coord_by_node_id)
            if path is None:
                print(f"[street_network] No path found between street nodes {start} and {end}")
                continue
            for u, v in zip(path, path[1:]):
                segments.append(adj[u][v])
        result[edge_id] = segments

    return result


def match_cluster_houses_to_street_network(
        clusters: ClusterType,
        clean_plot_data: list[CleanPlotData],
        merged_buildings: list[MergedBuildingData],
        provider_to_street_node: dict[NodeId_int, int],
        street_network_data: BackendSimpleStreetPayload,
) -> dict[int, dict[int, list[EdgeId_int]]]:
    """
    Connects every building on a cluster's plots directly to its provider via the
    shortest path on the street network. Unlike provider-provider connections, a
    house's service line isn't a real, ambiguous cable route we need to reconstruct -
    the shortest path is a reasonable proxy.
    A building's own street node comes from street_network_data["map"] (building_id ->
    node_id, a separate id space from the building id itself - see add_house_nodes in
    the backend); the "house_conn" edge from that node to the actual street tap point
    is just the last hop find_shortest_path walks. Uses merged_buildings (grouped by
    id_plot) for the candidate building ids per plot.
    cluster["plot_ids"] holds plot indices (positions in clean_plot_data), not plot ids.
    Returns cluster_id -> {building_id: [street_edge_id, ...]} ordered provider->house.
    The frontend uses the ordered paths together with active network_edge_segments to
    determine per-scenario tap points dynamically.
    """
    adj, coord_by_node_id = build_street_adjacency(street_network_data)
    building_to_street_node = street_network_data["map"]

    merged_by_plot_id: dict[int, list[MergedBuildingData]] = defaultdict(list)
    for mb in merged_buildings:
        merged_by_plot_id[mb["id_plot"]].append(mb)

    result: dict[int, dict[int, list[EdgeId_int]]] = {}
    for cluster_id, cluster in clusters.items():
        provider_street_node = provider_to_street_node.get(cluster["provider_id"])
        if provider_street_node is None:
            print(f"[street_network] No street node for provider {cluster['provider_id']}")
            continue

        building_paths: dict[int, list[EdgeId_int]] = {}
        for plot_idx in cluster["plot_ids"]:
            plot_id = clean_plot_data[plot_idx]["id"]

            for mb in merged_by_plot_id.get(plot_id, []):
                building_id = mb["id"]
                house_street_node = building_to_street_node.get(building_id)
                if house_street_node is None:
                    print(f"[street_network] No street node for building {building_id}")
                    continue

                path = find_shortest_path(provider_street_node, house_street_node, adj, coord_by_node_id)
                if path is None:
                    print(
                        f"[street_network] No path found between provider {cluster['provider_id']} and building {building_id}")
                    continue

                building_paths[building_id] = [adj[u][v] for u, v in zip(path, path[1:])]

        result[cluster_id] = building_paths

    return result


def build_clean_street_network(
        street_network_data: BackendSimpleStreetPayload,
        provider_to_street_node: dict[NodeId_int, int],
        network_edge_segments: dict[int, list[EdgeId_int]],
        hc_segments: dict[int, dict[int, list[EdgeId_int]]],
        merged_building_ids: set[int],
) -> CleanStreetNetwork:
    """
    Assembles the frontend-facing simplified street network: street edges used by
    provider-provider connections (tagged by network edge via network_edge_segments)
    and house-provider connections (tagged by cluster via hc_segments), plus
    the nodes they touch and lookup mappings.
    """
    edge_by_id = {edge["edge_id"]: edge for edge in street_network_data["edges"]}
    coord_by_node_id = {node["node_id"]: node["coord"] for node in street_network_data["nodes"]}

    used_provider_edge_ids: set[EdgeId_int] = {eid for segs in network_edge_segments.values() for eid in segs}
    used_house_edge_ids: set[EdgeId_int] = {eid for paths in hc_segments.values() for path in paths.values() for eid in
                                            path}

    clean_edges: list[CleanStreetEdge] = []
    node_degree: dict[int, int] = defaultdict(int)

    for edge_id in used_provider_edge_ids:
        a, b = edge_by_id[edge_id]["node_ids"]
        clean_edges.append(CleanStreetEdge(edge_id=edge_id, node_ids=(a, b), kind="provider_provider"))
        node_degree[a] += 1
        node_degree[b] += 1

    for edge_id in used_house_edge_ids:
        if edge_id not in used_provider_edge_ids:  # avoid duplicates
            a, b = edge_by_id[edge_id]["node_ids"]
            clean_edges.append(CleanStreetEdge(edge_id=edge_id, node_ids=(a, b), kind="house_provider"))
            node_degree[a] += 1
            node_degree[b] += 1

    clean_nodes = [
        CleanStreetNode(node_id=node_id, coord=coord_by_node_id[node_id], degree=degree)
        for node_id, degree in node_degree.items()
    ]

    return CleanStreetNetwork(
        nodes=clean_nodes,
        edges=clean_edges,
        provider_to_street_node=dict(provider_to_street_node),
        building_to_street_node={
            bid: nid for bid, nid in street_network_data["map"].items()
            if bid in merged_building_ids
        },
        network_edge_segments={k: list(dict.fromkeys(v)) for k, v in network_edge_segments.items()},
        hc_segments=hc_segments,
    )


def run_street_network_matching(
        street_network_data: BackendSimpleStreetPayload,
        grid_nodes: list[GridNode],
        grid_edges: list[GridEdge],
        base_input_network_vertices: list[InputNetworkVertex],
        base_input_network_edges: list[InputNetworkEdge],
        provider_reachability: MultiReachabilityMap,
        clusters: ClusterType,
        clean_plot_data: list[CleanPlotData],
        merged_buildings: list[MergedBuildingData],
) -> CleanStreetNetwork:
    """
    Full pipeline: patches known gaps in the street network, matches providers onto
    it, routes provider-provider connections along their real cable paths, routes
    house-provider connections via shortest path, and assembles the result into a
    CleanStreetNetwork ready for the frontend. Mutates street_network_data in place
    (manual patches).
    """
    # add_manual_edges(street_network_data, MANUAL_STREET_NETWORK_PATCHES)

    grid_coord_by_node_id = {node["node_id"]: node["coord"] for node in grid_nodes}
    provider_ids = {v.id for v in base_input_network_vertices if not v.demand_node and not v.injection_elec}
    provider_coords = {pid: grid_coord_by_node_id[pid] for pid in provider_ids}

    provider_to_street_node = match_providers_to_street_network(provider_coords, street_network_data)

    provider_edges = [
        (e.id, e.from_vertex_id, e.to_vertex_id)
        for e in base_input_network_edges
        if e.from_vertex_id in provider_ids and e.to_vertex_id in provider_ids
    ]
    network_edge_segments = match_provider_edges_to_street_network(
        provider_to_street_node, provider_edges, provider_reachability, grid_nodes, grid_edges, street_network_data,
    )

    hc_segments_by_cluster = match_cluster_houses_to_street_network(
        clusters, clean_plot_data, merged_buildings, provider_to_street_node, street_network_data,
    )

    # re-key from cluster_id to InputNetworkEdge.id for consistency with network_edge_segments
    demand_vertex_ids = {v.id for v in base_input_network_vertices if v.demand_node}
    cluster_edge_id = {e.to_vertex_id: e.id for e in base_input_network_edges if e.to_vertex_id in demand_vertex_ids}
    hc_segments = {
        cluster_edge_id[cid]: building_paths
        for cid, building_paths in hc_segments_by_cluster.items()
        if cid in cluster_edge_id
    }

    merged_building_ids = {mb["id"] for mb in merged_buildings}
    return build_clean_street_network(
        street_network_data, provider_to_street_node, network_edge_segments, hc_segments, merged_building_ids,
    )


if __name__ == "__main__":
    # import anyio
    # from matplotlib import pyplot as plt

    # from app.data_provider.data_store import get_data_store

    # Set to a specific network edge id to highlight its street segments, or None
    HIGHLIGHT_NETWORK_EDGE_ID: Optional[int] = 28

    # TODO: this won't work anymore because the data store won't have this, load similar to "process_backend_data()"
    # data_store = get_data_store()
    # anyio.run(data_store.load_all_async)
    #
    # street_network_data = data_store.street_network_data
    # clean_street_network = data_store.clean_street_network
    #
    # coord_by_node_id = {node["node_id"]: node["coord"] for node in street_network_data["nodes"]}
    # edge_by_id = {edge["edge_id"]: edge for edge in street_network_data["edges"]}
    #
    # grid_coord_by_node_id = {node["node_id"]: node["coord"] for node in data_store.grid_network_data["nodes"]}
    # provider_coords = {
    #     pid: grid_coord_by_node_id[pid] for pid in clean_street_network.provider_to_street_node
    # }
    #
    # # all street edge ids that belong to any network edge
    # network_edge_ids_set: set[int] = {
    #     eid for segs in clean_street_network.network_edge_segments.values() for eid in segs
    # }
    # highlight_ids: set[int] = set(
    #     clean_street_network.network_edge_segments.get(HIGHLIGHT_NETWORK_EDGE_ID, [])
    # ) if HIGHLIGHT_NETWORK_EDGE_ID is not None else set()
    #
    # print(f"Available network edge ids: {sorted(clean_street_network.network_edge_segments.keys())}")
    #
    # fig, ax = plt.subplots(figsize=(20, 20))
    #
    # for edge_id in network_edge_ids_set:
    #     a, b = edge_by_id[edge_id]["node_ids"]
    #     (xa, ya), (xb, yb) = coord_by_node_id[a], coord_by_node_id[b]
    #     if edge_id in highlight_ids:
    #         ax.plot([xa, xb], [ya, yb], color="red", linewidth=3, zorder=3)
    #     else:
    #         ax.plot([xa, xb], [ya, yb], color="deepskyblue", linewidth=1.5, zorder=2)
    #
    # provider_xs = [coord[0] for coord in provider_coords.values()]
    # provider_ys = [coord[1] for coord in provider_coords.values()]
    # ax.scatter(provider_xs, provider_ys, color="orange", s=80, zorder=4)
    #
    # for provider_id, coord in provider_coords.items():
    #     ax.annotate(str(provider_id), coord, fontsize=7, zorder=5)
    #
    # ax.set_aspect("equal")
    # ax.set_axis_off()
    # title = f"Network edge {HIGHLIGHT_NETWORK_EDGE_ID} highlighted" if HIGHLIGHT_NETWORK_EDGE_ID is not None else "All provider-provider street segments"
    # ax.set_title(title)
    # plt.show()
