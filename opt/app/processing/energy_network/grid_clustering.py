
import heapq
from collections import defaultdict

from app.data_models.back_end_model_data import NodeId_int, EdgeId_int, GridEdge
from app.data_models.processing_types import ConsumerReachabilityMap, ClusterByProviderType, MultiReachabilityMap
from app.processing.energy_network.grid_filtering import build_reachability_map, build_multi_reachability_map


def shortest_path_edges(
    adj: dict[NodeId_int, dict[NodeId_int, EdgeId_int]],
    grid_edge_dict: dict[EdgeId_int, GridEdge],
    start_id: NodeId_int,
    target_ids: set[NodeId_int],
) -> dict[NodeId_int, tuple[float, set[EdgeId_int]]]:
    """
    Dijkstra from start_id, stops when all targets are reached.
    Returns {target_id: (total_length, set of edge_ids on shortest path)}
    """
    # (cost, node, edges_so_far)
    heap = [(0.0, start_id, frozenset())]
    visited: dict[NodeId_int, float] = {}
    results = {}

    while heap and len(results) < len(target_ids):
        cost, node, edges = heapq.heappop(heap)

        if node in visited:
            continue
        visited[node] = cost

        if node in target_ids and node != start_id:
            results[node] = (cost, set(edges))
            continue  # don't traverse past targets

        for neighbor, edge_id in adj[node].items():
            if neighbor not in visited:
                new_cost = cost + grid_edge_dict[edge_id]["length"]
                heapq.heappush(heap, (new_cost, neighbor, edges | {edge_id}))

    return results


def rebuild_reachability_maps(
    grid_edges: list[GridEdge],
    consumer_node_ids: set[NodeId_int],
    provider_node_ids: set[NodeId_int],
    all_provider_node_ids: set[NodeId_int],
    split_pairs: dict[tuple[NodeId_int, NodeId_int], NodeId_int] | None = None,
) -> tuple[ConsumerReachabilityMap, MultiReachabilityMap]:
    adj: dict = {}
    adj_occ: dict = {}
    for row in grid_edges:
        a, b = row["node_ids"]
        eid, occ = row["edge_id"], row["occurrence"]
        adj.setdefault(a, {})[b] = eid
        adj.setdefault(b, {})[a] = eid
        adj_occ.setdefault(a, {})[b] = (eid, occ)
        adj_occ.setdefault(b, {})[a] = (eid, occ)
    consumer_reachability = build_reachability_map(adj, consumer_node_ids, provider_node_ids)
    consumer_reachable = {p for entry in consumer_reachability.values() for p in entry}
    # Use all_provider_node_ids as end_node_ids to match filter_grid's blocking behaviour:
    # any LV_TRANS/LV_DIST node stops BFS even if it has no consumers and is not in
    # provider_node_ids (found_providers). Without this, BFS tunnels through missing
    # blockers and creates spurious inter-provider connections.
    # VP nodes in provider_node_ids are not LV_TRANS/LV_DIST, so add them explicitly.
    provider_reachability = build_multi_reachability_map(adj_occ, consumer_reachable, all_provider_node_ids | provider_node_ids)
    # Remove A-B entries for pairs where a midpoint VP was inserted.
    # build_multi_reachability_map may still find A-B via paths that bypass VP;
    # deleting here ensures only A→VP and VP→B edges get built.
    for a, b in (split_pairs or ()):
        provider_reachability.get(a, {}).pop(b, None)
        provider_reachability.get(b, {}).pop(a, None)
    return consumer_reachability, provider_reachability


def find_midpoint_node(
    provider_a: NodeId_int,
    provider_b: NodeId_int,
    inter_edges: set[EdgeId_int],
    grid_edge_dict: dict[EdgeId_int, GridEdge],
    edge_length: dict[EdgeId_int, float],
    excluded: set[NodeId_int],
) -> NodeId_int | None:
    """
    Finds the node on the shortest path A→B (restricted to inter_edges) closest
    to the cable midpoint. Returns None if no eligible intermediate node exists.
    excluded: nodes that must not be chosen (existing providers + consumer nodes).
    """
    adj: dict[NodeId_int, dict[NodeId_int, EdgeId_int]] = defaultdict(dict)
    for eid in inter_edges:
        a, b = grid_edge_dict[eid]["node_ids"]
        adj[a][b] = eid
        adj[b][a] = eid

    dist: dict[NodeId_int, float] = {provider_a: 0.0}
    prev: dict[NodeId_int, NodeId_int | None] = {provider_a: None}
    heap = [(0.0, provider_a)]
    visited: set[NodeId_int] = set()

    while heap:
        cost, node = heapq.heappop(heap)
        if node in visited:
            continue
        visited.add(node)
        if node == provider_b:
            break
        for neighbor, eid in adj[node].items():
            new_cost = cost + edge_length[eid]
            if neighbor not in dist or new_cost < dist[neighbor]:
                dist[neighbor] = new_cost
                prev[neighbor] = node
                heapq.heappush(heap, (new_cost, neighbor))

    if provider_b not in dist:
        return None

    path: list[NodeId_int] = []
    node = provider_b
    while node is not None:
        path.append(node)
        node = prev.get(node)
    path.reverse()

    if len(path) < 3:
        return None

    d_total = dist[provider_b]
    d_target = d_total / 2
    d_acc = 0.0

    for i in range(len(path) - 1):
        u, v = path[i], path[i + 1]
        l = edge_length[adj[u][v]]
        d_next = d_acc + l
        if d_next >= d_target:
            candidate = u if abs(d_acc - d_target) <= abs(d_next - d_target) else v
            if candidate not in excluded:
                return candidate
            return None
        d_acc = d_next

    return None


def add_midpoint_providers(
    provider_node_ids: set[NodeId_int],
    consumer_node_ids: set[NodeId_int],
    transformer_node_ids: set[NodeId_int],
    consumer_reachability: ConsumerReachabilityMap,
    provider_reachability: MultiReachabilityMap,
    grid_edge_dict: dict[EdgeId_int, GridEdge],
    edge_length: dict[EdgeId_int, float],
) -> tuple[set[NodeId_int], dict[tuple[NodeId_int, NodeId_int], NodeId_int]]:
    """
    For each inter-provider pair (A, B) with consumers along the cable path,
    inserts the cable midpoint node into provider_node_ids. Only processes pairs
    where both A and B are transformer nodes (LV_TRANSFORMER_KEY). Rebuilding the
    reachability maps afterwards splits A-B into A→mid and mid→B, and lets
    get_nearest_provider_clustering assign transit consumers to mid naturally.

    Returns (extended_provider_node_ids, split_pairs) where split_pairs is a dict
    mapping (min_a, max_b) → vp_node_id for each pair where a midpoint was inserted.
    Keys give the pairs to remove from provider_reachability; values give the VP node ids
    whose names can be resolved by the caller using grid_nodes.
    """
    extended = set(provider_node_ids)
    split_pairs: dict[tuple[NodeId_int, NodeId_int], NodeId_int] = {}
    seen_pairs: set[tuple[NodeId_int, NodeId_int]] = set()

    for provider_a, reachable in provider_reachability.items():
        for provider_b, info in reachable.items():
            pair = (min(provider_a, provider_b), max(provider_a, provider_b))
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)

            if provider_a not in transformer_node_ids or provider_b not in transformer_node_ids:
                continue

            inter_edges = info["edges"]

            has_transit = any(
                conn_info["edges"] & inter_edges
                for c_reachable in consumer_reachability.values()
                for prov_id, conn_info in c_reachable.items()
                if prov_id in {provider_a, provider_b}
            )
            if not has_transit:
                continue

            midpoint = find_midpoint_node(
                provider_a, provider_b, inter_edges,
                grid_edge_dict, edge_length,
                excluded=extended | consumer_node_ids,
            )
            if midpoint is not None:
                extended.add(midpoint)
                split_pairs[pair] = midpoint

    return extended, split_pairs


def get_reachability_clustering(
    consumer_reachability: ConsumerReachabilityMap,
    provider_node_ids: set[NodeId_int],
    grid_edge_dict: dict[EdgeId_int, GridEdge],
) -> ClusterByProviderType:
    """
    Returns {
        provider_id: {
            "provider_id": provider_id,
            "consumers": {consumer_id: set[edge_ids]},  # shortest path edges per consumer
            "edge_usage": {edge_id: int},                # how many consumers use this edge
            "plot_ids": set[int],                        # not populated (pass consumer_node_to_plot if needed)
        }
    }
    """
    adj: dict[NodeId_int, dict[NodeId_int, EdgeId_int]] = defaultdict(dict)

    for row in grid_edge_dict.values():
        a, b = row["node_ids"]
        edge_id = row["edge_id"]
        adj[a][b] = edge_id
        adj[b][a] = edge_id

    clusters: ClusterByProviderType = {
        p: {"provider_id": p, "consumers": {}, "edge_usage": {}, "plot_ids": set()}
        for p in provider_node_ids
    }

    for consumer_id, reachable_providers in consumer_reachability.items():
        if not reachable_providers:
            continue

        shortest_paths = shortest_path_edges(
            adj, grid_edge_dict, consumer_id, set(reachable_providers.keys())
        )

        for provider_id, (_, path_edges) in shortest_paths.items():
            clusters[provider_id]["consumers"][consumer_id] = path_edges

    return clusters


def get_nearest_provider_clustering(
    consumer_reachability: ConsumerReachabilityMap,
    provider_node_ids: set[NodeId_int],
    grid_edge_dict: dict[EdgeId_int, GridEdge],
    consumer_node_to_plot: dict[NodeId_int, int],
    plot_to_consumer_node: dict[int, list[NodeId_int]],
) -> ClusterByProviderType:
    """
    Assigns each plot's consumers exclusively to the nearest provider by Dijkstra distance.
    All consumers on the same plot are guaranteed to belong to the same cluster.
    Returns {
        provider_id: {
            "provider_id": provider_id,
            "consumers": {consumer_id: set[EdgeId_int]},  # shortest path edges
            "edge_usage": {},
            "plot_ids": set[int],  # plot indices belonging to this cluster
        }
    }
    """
    adj: dict[NodeId_int, dict[NodeId_int, EdgeId_int]] = defaultdict(dict)
    for row in grid_edge_dict.values():
        a, b = row["node_ids"]
        edge_id = row["edge_id"]
        adj[a][b] = edge_id
        adj[b][a] = edge_id

    clusters: ClusterByProviderType = {
        p: {"provider_id": p, "consumers": {}, "edge_usage": defaultdict(int), "plot_ids": set()}
        for p in provider_node_ids
    }

    # Pre-compute shortest paths for all consumers with reachable providers
    consumer_paths: dict[NodeId_int, dict[NodeId_int, tuple[float, set[EdgeId_int]]]] = {}
    for consumer_id, reachable_providers in consumer_reachability.items():
        if not reachable_providers:
            continue
        paths = shortest_path_edges(adj, grid_edge_dict, consumer_id, set(reachable_providers.keys()))
        if paths:
            consumer_paths[consumer_id] = paths

    # Assign per plot so all consumers on the same plot go to the same cluster
    processed_plots: set[int] = set()
    for consumer_id in consumer_paths:
        plot_idx = consumer_node_to_plot.get(consumer_id)
        if plot_idx is None or plot_idx in processed_plots:
            continue
        processed_plots.add(plot_idx)

        plot_consumers = [c for c in plot_to_consumer_node.get(plot_idx, []) if c in consumer_paths]
        if not plot_consumers:
            continue

        # Nearest provider = minimum Dijkstra distance across all consumers on this plot
        nearest_provider = min(
            (provider_id for c in plot_consumers for provider_id in consumer_paths[c]),
            key=lambda p: min(consumer_paths[c][p][0] for c in plot_consumers if p in consumer_paths[c]),
        )

        # Assign every consumer on the plot to the nearest provider
        for c in plot_consumers:
            if nearest_provider in consumer_paths[c]:
                _, path_edges = consumer_paths[c][nearest_provider]
            else:
                # nearest_provider not in this consumer's reachable set — run direct Dijkstra
                extra = shortest_path_edges(adj, grid_edge_dict, c, {nearest_provider})
                _, path_edges = extra[nearest_provider] if extra else (0.0, set())
            clusters[nearest_provider]["consumers"][c] = path_edges

        clusters[nearest_provider]["plot_ids"].add(plot_idx)

    return clusters
