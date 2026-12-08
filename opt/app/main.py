# this main.py allows us to run scripts in here without needing to run fastapi's setup
from app.data_models.input_grid_model import InputGridNetwork, InputNetworkVertex, InputNetworkEdge, InputUserNetwork, ClusterUserInput
from app.data_models.output_models import HeatTechnologyType
from app.data_provider.data_store import DataStore, get_data_store
from app.opt_solver.network_math_model.solve_network import solve_current_network
from app.postprocessing.solve_and_clean import solve_and_clean_network
from app.processing.energy_network.graph_chopping import chop_network
from app.opt_solver.retrofit_math_model.retrofit_main import load_all_retrofit_costs, calculate_single_retrofit_measure
from app.constants.network_defaults import DEFAULT_NETWORK_PARAMS
# from app.opt_solver.network_math_model.export_model import solve_mps_with_scip  # requires pyscipopt, currently disabled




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


def plot_network_interactive(store: DataStore, net: InputGridNetwork,
                             highlight_edges: list[int] | None = None,
                             highlight_nodes: list[int] | None = None) -> None:
    import matplotlib.pyplot as plt
    import geopandas as gpd
    from shapely.geometry import Point, LineString
    from app.data_models.back_end_model_data import WGS84_CRS

    grid_nodes = store.grid_network_data["nodes"]
    node_lookup = {node["node_id"]: i for i, node in enumerate(grid_nodes)}
    clusters = store.clusters
    source_to_transformer = store.source_to_transformer

    # coords — mirrors DEBUG_FLAG_CLUSTER exactly
    vertex_coords: dict[int, tuple] = {}
    for v in net.vertices:
        if not v.demand_node and not v.injection_elec and v.id in node_lookup:
            vertex_coords[v.id] = grid_nodes[node_lookup[v.id]]["coord"]
    for v in net.vertices:
        if v.demand_node and clusters and v.id in clusters:
            consumer_coords = [
                grid_nodes[node_lookup[cid]]["coord"]
                for cid in clusters[v.id]["consumers"]
                if cid in node_lookup
            ]
            if consumer_coords:
                vertex_coords[v.id] = (
                    sum(c[0] for c in consumer_coords) / len(consumer_coords),
                    sum(c[1] for c in consumer_coords) / len(consumer_coords),
                )
    for v in net.vertices:
        if v.injection_elec:
            transformer_id = source_to_transformer.get(v.id)
            if transformer_id is not None and transformer_id in node_lookup:
                tx, ty = grid_nodes[node_lookup[transformer_id]]["coord"]
                vertex_coords[v.id] = (tx + 0.0001, ty)

    providers     = [v for v in net.vertices if not v.demand_node and not v.injection_elec and v.id in vertex_coords]
    cluster_verts = [v for v in net.vertices if v.demand_node and v.id in vertex_coords]
    source_verts  = [v for v in net.vertices if v.injection_elec and v.id in vertex_coords]
    all_verts     = providers + cluster_verts + source_verts

    nodes_gdf = gpd.GeoDataFrame(
        [{"id": v.id, "name": v.name or str(v.id), "type": "source" if v.injection_elec else ("cluster" if v.demand_node else "provider")} for v in all_verts],
        geometry=[Point(vertex_coords[v.id]) for v in all_verts],
        crs=WGS84_CRS,
    )
    edges_gdf = gpd.GeoDataFrame(
        [{"id": e.id, "geometry": LineString([vertex_coords[e.from_vertex_id], vertex_coords[e.to_vertex_id]])}
         for e in net.edges if e.from_vertex_id in vertex_coords and e.to_vertex_id in vertex_coords],
        geometry="geometry", crs=WGS84_CRS,
    )

    hi_edge_ids = set(highlight_edges or [])
    hi_node_ids = set(highlight_nodes or [])

    fig, ax = plt.subplots(figsize=(20, 20))
    normal_e = edges_gdf[~edges_gdf["id"].isin(hi_edge_ids)]
    hi_e     = edges_gdf[edges_gdf["id"].isin(hi_edge_ids)]
    if not normal_e.empty:
        normal_e.plot(ax=ax, color='deepskyblue', alpha=0.6, linewidth=2)
    if not hi_e.empty:
        hi_e.plot(ax=ax, color='yellow', alpha=1.0, linewidth=3, linestyle='--', zorder=4)
    nodes_gdf[(nodes_gdf["type"] == "provider") & (~nodes_gdf["id"].isin(hi_node_ids))].plot(ax=ax, color='red',    markersize=75,  alpha=0.8)
    nodes_gdf[(nodes_gdf["type"] == "cluster")  & (~nodes_gdf["id"].isin(hi_node_ids))].plot(ax=ax, color='orange', markersize=60,  alpha=0.8)
    nodes_gdf[(nodes_gdf["type"] == "source")   & (~nodes_gdf["id"].isin(hi_node_ids))].plot(ax=ax, color='green',  markersize=120, alpha=0.9)
    hi_n = nodes_gdf[nodes_gdf["id"].isin(hi_node_ids)]
    if not hi_n.empty:
        hi_n.plot(ax=ax, color='yellow', markersize=180, marker='*', alpha=1.0, zorder=6)
    ax.set_axis_off()
    if net.name:
        ax.set_title(net.name)

    # invisible scatter overlay for node hover
    xs     = [vertex_coords[v.id][0] for v in all_verts]
    ys     = [vertex_coords[v.id][1] for v in all_verts]
    labels = [f"{v.name or '?'} (id={v.id})" for v in all_verts]
    sc_nodes = ax.scatter(xs, ys, s=120, alpha=0, zorder=10)

    # invisible scatter overlay for edge hover (midpoints)
    valid_edges = [e for e in net.edges if e.from_vertex_id in vertex_coords and e.to_vertex_id in vertex_coords]
    ex = [(vertex_coords[e.from_vertex_id][0] + vertex_coords[e.to_vertex_id][0]) / 2 for e in valid_edges]
    ey = [(vertex_coords[e.from_vertex_id][1] + vertex_coords[e.to_vertex_id][1]) / 2 for e in valid_edges]
    elabels = [f"Kante id={e.id}" for e in valid_edges]
    sc_edges = ax.scatter(ex, ey, s=60, alpha=0, zorder=9)

    # directional arrows at midpoint of each edge (i→j orientation) — single quiver call for performance
    arrow_u = [vertex_coords[e.to_vertex_id][0] - vertex_coords[e.from_vertex_id][0] for e in valid_edges]
    arrow_v = [vertex_coords[e.to_vertex_id][1] - vertex_coords[e.from_vertex_id][1] for e in valid_edges]
    ax.quiver(ex, ey, arrow_u, arrow_v,
        angles='xy', scale_units='xy', scale=8,
        color='navy', width=0.0015, headwidth=4, headlength=5,
        alpha=0.8, zorder=5)

    annot = ax.annotate(
        "", xy=(0, 0), xytext=(10, 10), textcoords="offset points",
        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="gray", alpha=0.9),
        fontsize=9,
    )
    annot.set_visible(False)

    def on_hover(event):
        if event.inaxes != ax:
            annot.set_visible(False)
            fig.canvas.draw_idle()
            return
        cont, ind = sc_nodes.contains(event)
        if cont:
            idx = ind["ind"][0]
            annot.xy = (xs[idx], ys[idx])
            annot.set_text(labels[idx])
            annot.set_visible(True)
            fig.canvas.draw_idle()
            return
        cont, ind = sc_edges.contains(event)
        if cont:
            idx = ind["ind"][0]
            annot.xy = (ex[idx], ey[idx])
            annot.set_text(elabels[idx])
            annot.set_visible(True)
        else:
            annot.set_visible(False)
        fig.canvas.draw_idle()

    fig.canvas.mpl_connect("motion_notify_event", on_hover)
    plt.tight_layout()
    plt.show()


def main():
    store = get_data_store()
    store.load_all()
    print("✅ Store loaded (local dev)")

    # result = calculate_single_retrofit_measure(store.input_houses[542], store.retrofit_measures[542])
    # print(result)

    provider_names: list[str] = [
                                "A32","KV/VA1",
                                "VP_A32_A45",
                                # "KV/VA8",
                                # "KV/VA18", 
                                # "A11", 
                                # "KV/VA19",
                                # "KV/VA9",
                                # "KV/VA21", 
                                # "KV/VA22",
                                "A45",
                                "VP_A4_A45",
                                # "KV/VA11",
                                # "KV/VA10",
                                "KV/VA222",
                                "A4", # activate A4 for infeasibility
                                # "KV/VA12","KV/VA13",
                                "KV/VA2",
                                "KV/VA104",
                                "KV/VA3",
                                "KV/VA173",
                                 ]  # provider names only; _cluster and _source nodes are added automatically

    print(f"[main] {len(store.base_input_network.vertices)}, {len(store.base_input_network.edges)}")

    # local_network: InputGridNetwork = store.base_input_network
    local_network: InputGridNetwork = build_node_network(store.base_input_network, provider_names)
    #local_network: InputGridNetwork = build_transformer_network(store.base_input_network, transformer_name="A45", depth=1)

    # chopped_network = chop_network(store.base_input_network)

    # plot_network_interactive(
    #     store, store.base_input_network,
    #     #highlight_edges=[7, 11, 13, 15, 20, 21, 25, 28, 29, 39, 44, 47, 48, 49, 63],
    #     highlight_nodes=[],
    # )

    # solved_network = solve_and_clean_network(
    #     net=store.base_input_network,
    #     #net = local_network,
    #     param=DEFAULT_NETWORK_PARAMS,
    #     cluster_cost_functions=store.cluster_cost_functions,
    #     retrofit_costs=store.retrofit_costs,
    #     source_to_transformer=store.source_to_transformer,
    #     fix_tec=None # "hp", "dh", None are possible
    # )

    # user_input = InputUserNetwork(
    #     # global constraints (override all clusters when set):
    #     # t=HeatTechnologyType(dh=1.0, hp=0.0),   # force district heating everywhere
    #     # x_retro_lb=0.2,                          # at least 20 % renovated globally
    #     # per-cluster overrides:
    #     # cluster=[
    #     #     # ClusterUserInput(id=<cluster_id>, t=HeatTechnologyType(dh=0.0, hp=1.0)),
    #     #     # ClusterUserInput(id=<cluster_id>, x_retro_fix=0.5),
    #     #     # ClusterUserInput(id=<cluster_id>, x_retro_lb=0.2, x_retro_ub=0.8),
    #     # ],
    # )

    solved_network = solve_and_clean_network(
        net=store.base_input_network,
        # net = local_network,
        param=DEFAULT_NETWORK_PARAMS,
        cluster_cost_functions=store.cluster_cost_functions,
        retrofit_costs=store.retrofit_costs,
        source_to_transformer=store.source_to_transformer,
        pw_retrofit=True,
        hp_cost_mode='linear',
        pr_model_e = False,
        pr_model_dh = False,
        ifs=False,
        max_iter=1,
        export_model_to_gms = False,
        save_solution = True,
        # user_input=user_input,
    )

    # solve_mps_with_scip(export_presolved_gms=True, export_root_node_gms=True)

    print("stop")


if __name__ == "__main__":
    import time

    DEBUG_FLAG = True

    start = time.time()
    main()
    
    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
