import heapq
import math

from app.data_models.input_grid_model import InputGridNetwork
from app.data_provider.data_store import get_data_store


def get_graph_structure(input_vertices, input_edges):
    nodes = [v.id for v in input_vertices]
    edges = [(l.from_vertex_id,l.to_vertex_id,l.length_km, l.id) for l in input_edges]
    sources = [v.id for v in input_vertices if v.injection_elec == True]
    return nodes,edges,sources

def balanced_multi_source_dijkstra(nodes, edges, sources, alpha=1.0):
    """
    Balanced Multi-Source Dijkstra with a penalty term.
    Pure Python implementation — no external libraries.

    Parameters:
        nodes   : Iterable of nodes
        edges   : Iterable of (u, v, w)
        sources : Iterable of starting nodes (roots)
        alpha   : Strength of the balancing penalty (float)

    Returns:
        dist[v]   : effective distance for each node
        parent[v] : predecessor of each node in the resulting forest
        owner[v]  : root (source) that owns each node
    """

    # --- Build adjacency list ---
    adj = {v: [] for v in nodes}
    for u, v, w, ID in edges:
        adj[u].append((v, w, ID))
        adj[v].append((u, w, ID))  # undirected; remove if graph is directed

    # --- Initialization ---
    dist = {v: float('inf') for v in nodes}
    parent = {v: None for v in nodes}
    owner = {v: None for v in nodes}
    size = {s: 1 for s in sources}
    edge_list: list[int] = []

    n = len(nodes)
    L_target = n / len(sources)  # expected tree size

    # Priority queue: (effective_distance, vertex, root)
    pq = []
    for s in sources:
        dist[s] = 0.0
        owner[s] = s
        heapq.heappush(pq, (0.0, s, s))

    # --- Penalty function ---
    def penalty(size, L_target):
        # Smooth cost increase for large trees
        return math.log(1.0 + size / L_target)

    # --- Main loop ---
    while pq:
        d_eff, u, r = heapq.heappop(pq)
        if owner[u] != r:
            continue  # outdated entry

        for v, w, ID in adj[u]:
            # Base distance without penalty
            base_dist = d_eff - alpha * penalty(size[r], L_target)
            new_dist = base_dist + w
            # Add penalty to effective distance
            d_eff_new = new_dist + alpha * penalty(size[r], L_target)

            if d_eff_new < dist[v]:
                dist[v] = d_eff_new
                parent[v] = u
                owner[v] = r
                heapq.heappush(pq, (d_eff_new, v, r))
                edge_list.append(ID)


        size[r] = size.get(r, 1) + 1

    edge_list.sort()

    return dist, parent, owner, edge_list

def chop_network(network: InputGridNetwork):

    nodes, edges, sources = get_graph_structure(network.vertices, network.edges)
    dist, parent, owner, edge_list = balanced_multi_source_dijkstra(nodes, edges, sources, alpha=1.0)

    chopped_network: InputGridNetwork = network.model_copy(deep=True)
    chopped_network.id = 1
    chopped_network.name = "chopped network"

    for l in chopped_network.edges:
        if l.id not in edge_list:
            l.no_dh = True
            # l.no_elec = True
    print("[Processing] Network chopped")
    return chopped_network



if __name__ == "__main__":
    store = get_data_store()
    store.load_all()
    chopped_network = chop_network(store.base_input_network)
    print("test")