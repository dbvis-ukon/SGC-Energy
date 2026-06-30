
import heapq
from collections import defaultdict

from app.data_models.back_end_model_data import NodeId_int, EdgeId_int, GridEdge
from app.data_provider.processing.processing_types import ConsumerReachabilityMap, ClusterType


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


def get_reachability_clustering(
    consumer_reachability: ConsumerReachabilityMap,
    provider_node_ids: set[NodeId_int],
    grid_edge_dict: dict[EdgeId_int, GridEdge],
) -> ClusterType:
    """
    Returns {
        provider_id: {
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

    clusters: ClusterType = {
        p: {"consumers": {}, "edge_usage": {}, "plot_ids": set()}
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
) -> ClusterType:
    """
    Assigns each plot's consumers exclusively to the nearest provider by Dijkstra distance.
    All consumers on the same plot are guaranteed to belong to the same cluster.
    Returns {
        provider_id: {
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

    clusters: ClusterType = {
        p: {"consumers": {}, "edge_usage": defaultdict(int), "plot_ids": set()}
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
