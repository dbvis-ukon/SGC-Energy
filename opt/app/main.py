# this main.py allows us to run scripts in here without needing to run fastapi's setup
from app.data_models.input_grid_model import InputGridNetwork, InputNetworkVertex, InputNetworkEdge
from app.data_models.retrofit_model import *
from app.data_provider.data_store import get_data_store
from app.data_provider.processing.sample.retrofit import RETROFIT_ENVELOPE, RETROFIT_HEATING, RETROFIT_HOT_WATER, \
    get_custom_retrofit_data, get_custom_house_input_data
from app.opt_solver.network_math_model.solve_network import solve_current_network, solve_and_clean_network
from app.data_provider.processing.graph_chopping import chop_network
from app.opt_solver.retrofit_math_model.retrofit_main import load_all_retrofit_costs, calculate_single_retrofit_measure
from app.opt_solver.network_math_model.parameter_values.default_param_network import DEFAULT_NETWORK_PARAMS




def build_transformer_network(network: InputGridNetwork, transformer_name: str, depth: int) -> InputGridNetwork:
    name_to_vertex: dict[str, InputNetworkVertex] = {v.name: v for v in network.vertices}
    id_to_vertex: dict[int, InputNetworkVertex] = {v.id: v for v in network.vertices}

    def is_provider(v: InputNetworkVertex) -> bool:
        return not v.demand_node and not v.injection_elec

    # provider-to-provider adjacency only (no cluster/source edges)
    adj: dict[int, set[int]] = {}
    for e in network.edges:
        fv = id_to_vertex.get(e.from_vertex_id)
        tv = id_to_vertex.get(e.to_vertex_id)
        if fv and tv and is_provider(fv) and is_provider(tv):
            adj.setdefault(fv.id, set()).add(tv.id)
            adj.setdefault(tv.id, set()).add(fv.id)

    start_id = name_to_vertex[transformer_name].id

    # BFS with hop limit: collect all providers within `depth` hops from the transformer
    visited: dict[int, int] = {start_id: 0}  # node_id -> hop count
    queue: list[tuple[int, int]] = [(start_id, 0)]
    result_ids: set[int] = set()
    while queue:
        node_id, hops = queue.pop(0)
        result_ids.add(node_id)
        if hops < depth:
            for nb in adj.get(node_id, set()):
                if nb not in visited:
                    visited[nb] = hops + 1
                    queue.append((nb, hops + 1))

    # add cluster and source nodes for each collected provider
    kept_ids: set[int] = set(result_ids)
    new_nodes: list[InputNetworkVertex] = []
    for v_id in result_ids:
        v = id_to_vertex[v_id]
        new_nodes.append(v)
        for suffix in ('_cluster', '_source'):
            candidate = name_to_vertex.get(f"{v.name}{suffix}") if v.name else None
            if candidate is not None and candidate.id not in kept_ids:
                kept_ids.add(candidate.id)
                new_nodes.append(candidate)

    new_edges = [e for e in network.edges if e.from_vertex_id in kept_ids and e.to_vertex_id in kept_ids]
    return InputGridNetwork(id=1, name=f"network around {transformer_name} (depth {depth})", vertices=new_nodes, edges=new_edges)


def build_node_network(network: InputGridNetwork, provider_names: list[str]) -> InputGridNetwork:
    name_to_vertex: dict[str, InputNetworkVertex] = {v.name: v for v in network.vertices}
    kept_ids: set[int] = set()
    new_nodes: list[InputNetworkVertex] = []

    for name in provider_names:
        for candidate in (name, f"{name}_cluster", f"{name}_source"):
            vertex = name_to_vertex.get(candidate)
            if vertex is not None and vertex.id not in kept_ids:
                kept_ids.add(vertex.id)
                new_nodes.append(vertex)

    new_edges = [e for e in network.edges if e.from_vertex_id in kept_ids and e.to_vertex_id in kept_ids]

    return InputGridNetwork(
        id=1,
        name="tiny network",
        vertices=new_nodes,
        edges=new_edges,
    )


def main():
    store = get_data_store()
    store.load_all()
    print("✅ Store loaded (local dev)")

    # result = calculate_single_retrofit_measure(store.input_houses[542], store.retrofit_measures[542])
    # print(result)

    provider_names: list[str] = ["A32", "KV/VA2","KV/VA16"]  # provider names only; _cluster and _source nodes are added automatically

    print(f"[main] {len(store.base_input_network.vertices)}, {len(store.base_input_network.edges)}")

    # local_network: InputGridNetwork = store.base_input_network
    local_network: InputGridNetwork = build_node_network(store.base_input_network, provider_names)
    #local_network: InputGridNetwork = build_transformer_network(store.base_input_network, transformer_name="A45", depth=1)

    # chopped_network = chop_network(store.base_input_network)

    # print(local_network.name)
    # print(f"new node num: {len(local_network.vertices)}")
    # print(f"new edge num: {len(local_network.edges)}")


    solved_network = solve_and_clean_network(
        net=store.base_input_network,
        param=DEFAULT_NETWORK_PARAMS,
        cluster_cost_functions=store.cluster_cost_functions,
        retrofit_costs=store.retrofit_costs,
        source_to_transformer=store.source_to_transformer,
        fix_tec=None,
        pw_retrofit=True,
        hp_cost_mode='linear',
        pr_model_e = False,
        pr_model_dh = False,
    )

    print("stop")


if __name__ == "__main__":
    import time

    DEBUG_FLAG = True

    start = time.time()
    main()
    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
