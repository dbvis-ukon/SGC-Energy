from collections import defaultdict, deque
from typing import cast, Counter

import numpy as np
from geopandas.array import GeometryArray
from geopandas.sindex import SpatialIndex

from app.data_models.base_data_types import NodeId_int, EdgeId_int, NodePairIds
from app.processing.data_graph_simplification.graph_helper.graph_cycles import get_cycles, collect_cycle_infos, \
    cluster_cycles
from app.processing.data_graph_simplification.graph_helper.graph_debug_draw import draw_graph, draw_current_network
from app.processing.data_graph_simplification.graph_helper.graph_helper import get_sorted_node_pair_ids, \
    reconnect_removed_nodes, resolve_edge_ids, insert_crossing_nodes, get_node_to_edge_map, build_segment_graph, \
    filter_building_hugging_edges
from app.processing.data_graph_simplification.simple_street_types import StreetNode, StreetEdge, IdAllocator, \
    CycleCluster, ClusterPaths
from app.processing.data_graph_simplification.simplification.cluster_paths import connect_junctions_to_graph, \
    find_cluster_paths, \
    simplify_cluster_paths, emit_cluster_paths
from app.processing.data_graph_simplification.simplification.cluster_simplification import classify_cluster_junctions, \
    compute_inner_voronoi
from app.processing.data_matching.cleaned_building_types import CleanPlotData, CleanBuildingData
from app.processing.data_parsing.osm.osm_graph_types import OSMNode, OSMEdge

WANTED_STREET_PLOT_TYPES = [
    'Strassenverkehr',
    'Strassenverkehr; Platz',
    'Strassenverkehr; Sport Freizeit Und Erholungsflaeche; Weg; Wohnbauflaeche',
    'Strassenverkehr; Sport Freizeit Und Erholungsflaeche; Weg',
    'Platz'
]

all_plot_types = ['Strassenverkehr', 'Hafenbecken; Industrie Und Gewerbeflaeche', 'Schiffsverkehr',
                  'Industrie Und Gewerbeflaeche; Flaeche Besonderer Funktionaler Praegung',
                  'Weg; Industrie Und Gewerbeflaeche',
                  'Fliessgewaesser', 'Flaeche Besonderer Funktionaler Praegung', 'Platz', 'Weg',
                  'Sport Freizeit Und Erholungsflaeche',
                  'Strassenverkehr; Platz', 'Industrie Und Gewerbeflaeche; Wohnbauflaeche',
                  'Weg; Industrie Und Gewerbeflaeche; Flaeche Besonderer Funktionaler Praegung', 'Bahnverkehr',
                  'Sport Freizeit Und Erholungsflaeche; Schiffsverkehr', 'Industrie Und Gewerbeflaeche',
                  'Sport Freizeit Und Erholungsflaeche; Flaeche Besonderer Funktionaler Praegung', 'Hafenbecken',
                  'Platz; Sport Freizeit Und Erholungsflaeche', 'Wohnbauflaeche',
                  'Sport Freizeit Und Erholungsflaeche; Industrie Und Gewerbeflaeche; Schiffsverkehr',
                  'Schiffsverkehr; Flaeche Besonderer Funktionaler Praegung',
                  'Strassenverkehr; Sport Freizeit Und Erholungsflaeche; Weg',
                  'Strassenverkehr; Sport Freizeit Und Erholungsflaeche; Weg; Wohnbauflaeche']

WANTED_STREET_TYPES = [
    'primary',
    'secondary',
    'tertiary',
    'living_street',
    'residential',
    'service',
    'cycleway',
    'track',
    'path',
    'footway',
    'pedestrian',
    'unclassified',
]

STREET_TYPE_RANK = {t: i for i, t in enumerate(WANTED_STREET_TYPES)}


def get_cluster_edge_type(cluster: CycleCluster, edges_by_id: dict[EdgeId_int, StreetEdge]) -> str:
    return min(
        (edges_by_id[eid]["type"] for eid in cluster["edge_ids"]),
        key=lambda t: STREET_TYPE_RANK.get(t, len(STREET_TYPE_RANK)),
    )


def get_length_per_type(edge_ids, edges_by_id, nodes_by_id) -> Counter:
    lengths: Counter = Counter()
    for eid in edge_ids:
        a, b = edges_by_id[eid]["node_ids"]
        pa, pb = np.asarray(nodes_by_id[a]["coord"]), np.asarray(nodes_by_id[b]["coord"])
        lengths[edges_by_id[eid]["type"]] += float(np.linalg.norm(pa - pb))
    return lengths


DEBUG_FLAG = True


def simplify_street_network(
        osm_nodes: list[OSMNode],
        osm_edges: list[OSMEdge],
        building_spatial_index: SpatialIndex,
        building_geometries: GeometryArray,
        plots_data: list[CleanPlotData],
        building_data: list[CleanBuildingData],
) -> tuple[list[StreetNode], list[StreetEdge], dict[NodeId_int, StreetNode]]:
    nodes_by_id: dict[NodeId_int, StreetNode] = {
        node["node_id"]: cast(StreetNode, cast(object, {**node, "degree": -1}))  # thanks static type checking!
        for node in osm_nodes
    }
    edges_by_id: dict[EdgeId_int, StreetEdge] = {}
    node_pair_to_street_edge: dict[NodePairIds, EdgeId_int] = {}
    edge_category_map: dict[str, set[EdgeId_int]] = defaultdict(set)
    for street in osm_edges:
        curr_street_edge_id = street["edge_id"]
        edges_by_id[curr_street_edge_id] = street
        node_pair_to_street_edge[get_sorted_node_pair_ids(street["node_ids"])] = curr_street_edge_id
        edge_category_map[street["type"]].add(curr_street_edge_id)

    curr_edge_ids: set[EdgeId_int] = set()
    # removed node -> edges it should snap onto once a later street type references it
    node_snap_edges: dict[NodeId_int, set[EdgeId_int]] = {}
    # removed edge -> edges that replaced it (follow this chain to resolve outdated snap candidates)
    edge_replacements: dict[EdgeId_int, set[EdgeId_int]] = {}
    # edges whose geometry we created (cluster paths, connectors), inherited by their splits
    synthetic_edge_ids: set[EdgeId_int] = set()
    # synthetic edges created since the last crossing check
    pending_check_edge_ids: set[EdgeId_int] = set()

    ids = IdAllocator(
        next_node_id=max(nodes_by_id) + 1,
        next_edge_id=max(edges_by_id) + 1,
    )

    for street_type in WANTED_STREET_TYPES:

        # print(street_type)

        # update edges but keep info on what we just added
        new_edge_ids: set[EdgeId_int] = set(edge_category_map[street_type])
        if len(new_edge_ids) == 0:
            continue
        # print(new_edge_ids)

        removed_hugging = filter_building_hugging_edges(
            street_type, new_edge_ids, nodes_by_id, edges_by_id, curr_edge_ids,
            building_spatial_index, building_geometries,
        )
        if DEBUG_FLAG and removed_hugging:
            print(f"{street_type}: dropped {len(removed_hugging)} edge(s) running along building walls")
        if len(new_edge_ids) == 0:
            continue

        num_reconnected = reconnect_removed_nodes(
            street_type, new_edge_ids, nodes_by_id, edges_by_id, node_pair_to_street_edge, curr_edge_ids, ids,
            node_snap_edges, edge_replacements, building_spatial_index, synthetic_edge_ids,
        )

        if DEBUG_FLAG and num_reconnected:
            print(f"{street_type}: reconnected {num_reconnected} removed node{'s' if num_reconnected > 1 else ''}")

        curr_edge_ids.update(new_edge_ids)
        # print(f"adding new {street_type} edges: ", get_length_per_type(curr_edge_ids, edges_by_id, nodes_by_id))

        # make the graph planar again where our own geometry is involved
        check_edge_ids = new_edge_ids | resolve_edge_ids(pending_check_edge_ids, curr_edge_ids, edge_replacements)
        num_crossings = insert_crossing_nodes(
            check_edge_ids, new_edge_ids, nodes_by_id, edges_by_id, node_pair_to_street_edge,
            curr_edge_ids, ids, edge_replacements, synthetic_edge_ids,
        )
        pending_check_edge_ids.clear()
        if DEBUG_FLAG and num_crossings:
            print(f"{street_type}: inserted {num_crossings} crossing node{'s' if num_crossings > 1 else ''}")

        # create topological graph, where nodes with degree == 2 are skipped so we focus on a reduced set
        node_to_edge_map, dead_ends, junctions = get_node_to_edge_map(curr_edge_ids, nodes_by_id, edges_by_id)
        segment_edges, node_to_segment_edges = build_segment_graph(node_to_edge_map, dead_ends | junctions,
                                                                   edges_by_id, new_edge_ids)

        sorted_cycles = get_cycles(segment_edges, node_to_segment_edges)

        cycle_infos = collect_cycle_infos(sorted_cycles, nodes_by_id, edges_by_id, segment_edges,
                                          building_spatial_index)

        clusters = cluster_cycles(cycle_infos, segment_edges)

        # ######################## Debug: show clusters about to get merged
        # if DEBUG_FLAG:  # and street_type == "path" or street_type == "footway" or street_type == "pedestrian":
        #     # print(sorted_cycles)
        #     # print(cycle_infos)
        #     # print(clusters)
        #
        #     curr_edges = []
        #     curr_node_ids = set()
        #
        #     for edge_id, edge in edges_by_id.items():
        #         if edge_id in curr_edge_ids:
        #             curr_edges.append(edge)
        #             curr_node_ids.update(edge["node_ids"])
        #
        #     curr_nodes = [node for node in nodes_by_id.values() if node["node_id"] in curr_node_ids]
        #
        #     draw_current_network(
        #         plots_data, building_data, curr_nodes, curr_edges, nodes_by_id,
        #         cluster_polygons=[c["polygon"] for c in cycle_infos],
        #     )
        # ########################

        for cluster_index, cluster in enumerate(clusters):
            junctions = classify_cluster_junctions(cluster, node_to_edge_map)

            attachments = junctions["attachment"]

            if len(attachments) == 0:
                # isolated piece: nothing to connect yet. Keep it, a later street type may attach to it
                continue

            if len(attachments) == 1:
                # dead-end blob: a single stub from the junction to the center of the region
                (junction_id,) = attachments
                center = cluster["polygon"].representative_point()
                cluster_paths = ClusterPaths(
                    node_coords=np.array([
                        [center.x, center.y],
                        nodes_by_id[junction_id]["coord"],
                    ], dtype=float),
                    edges=[(1, 0)],
                    junction_to_node={junction_id: 1},
                )
            else:
                voronoi_graph = compute_inner_voronoi(cluster, spacing=1.0)
                node_coords, edges, junction_to_node = connect_junctions_to_graph(
                    voronoi_graph, attachments, nodes_by_id, cluster["polygon"]
                )
                cluster_paths = find_cluster_paths(node_coords, edges, junction_to_node)

            simplified_paths = simplify_cluster_paths(cluster_paths, cluster["polygon"], tolerance=1.5)

            if False:  # DEBUG_FLAG:
                print(f"({len(cluster_paths['edges'])} -> {len(simplified_paths['edges'])} edges)")

                draw_graph(
                    simplified_paths["node_coords"],
                    simplified_paths["edges"],
                    polygon=cluster["polygon"],
                    title=f"{street_type} – C{cluster_index} simplified ",
                    node_size=15,
                )

            cluster_edge_type = get_cluster_edge_type(cluster, edges_by_id)
            # print("cluster paths:", street_type, cluster_edge_type)

            emitted = emit_cluster_paths(
                simplified_paths,
                cluster,
                junctions["attachment"],
                cluster_edge_type,
                nodes_by_id,
                edges_by_id,
                node_pair_to_street_edge,
                curr_edge_ids,
                ids,
                node_snap_edges,
                edge_replacements,
            )

            synthetic_edge_ids |= emitted
            pending_check_edge_ids |= emitted

        # print(f"after {street_type}: ", get_length_per_type(curr_edge_ids, edges_by_id, nodes_by_id))

    curr_edges: list[StreetEdge] = []
    curr_node_ids = set()

    for edge_id, edge in edges_by_id.items():
        if edge_id in curr_edge_ids:
            curr_edges.append(edge)
            curr_node_ids.update(edge["node_ids"])

    curr_nodes = [node for node in nodes_by_id.values() if node["node_id"] in curr_node_ids]

    print("done simplifying!")

    #########################################################################
    # Debug

    if DEBUG_FLAG and False:
        draw_current_network(
            plots_data,
            building_data,
            curr_nodes,
            curr_edges,
            nodes_by_id,
        )
    ###########################################################################

    return curr_nodes, curr_edges, nodes_by_id


def dfs_renumber(
        nodes: list[StreetNode],
        edges: list[StreetEdge],
) -> tuple[list[StreetNode], list[StreetEdge], dict[int, StreetNode], dict[NodeId_int, NodeId_int]]:
    """
    DFS-based renumbering of nodes and edges.

    Traverses the graph depth-first, assigning new IDs in traversal order —
    so consecutive numbers tend to follow chains, aiding visual orientation.
    """

    # --- Build adjacency: node_id -> list of (neighbor_id, edge_id) ---
    adjacency: dict[NodeId_int, list[tuple[NodeId_int, EdgeId_int]]] = defaultdict(list)
    for edge in edges:
        u, v = edge["node_ids"]
        adjacency[u].append((v, edge["edge_id"]))
        adjacency[v].append((u, edge["edge_id"]))

    # --- DFS ---
    old_to_new_node: dict[NodeId_int, NodeId_int] = {}
    old_to_new_edge: dict[EdgeId_int, EdgeId_int] = {}
    node_counter = NodeId_int(0)
    edge_counter = EdgeId_int(0)

    visited_nodes: set[NodeId_int] = set()
    visited_edges: set[EdgeId_int] = set()

    start_id = nodes[0]["node_id"]
    # Stack carries (node_id, edge_id_we_used_to_get_here | None)
    stack: list[tuple[NodeId_int, EdgeId_int | None]] = [(start_id, None)]

    while stack:
        node_id, via_edge_id = stack.pop()

        # Always claim the edge we traversed, even if node already visited (cross-edge)
        if via_edge_id is not None and via_edge_id not in visited_edges:
            visited_edges.add(via_edge_id)
            old_to_new_edge[via_edge_id] = EdgeId_int(edge_counter)
            edge_counter += 1

        if node_id in visited_nodes:
            continue  # node already numbered, but edge above is now claimed

        visited_nodes.add(node_id)
        old_to_new_node[node_id] = NodeId_int(node_counter)
        node_counter += 1

        for neighbor_id, edge_id in reversed(adjacency[node_id]):
            if neighbor_id not in visited_nodes:
                stack.append((neighbor_id, edge_id))

    # --- Connectivity check ---
    all_node_ids = {n["node_id"] for n in nodes}
    all_edge_ids = {n["edge_id"] for n in edges}
    is_fully_connected = visited_nodes == all_node_ids and visited_edges == all_edge_ids
    assert is_fully_connected, f"""Simplified network doesn't have all components 
    (nodes: {visited_nodes.symmetric_difference(all_node_ids)}, 
    edges: {visited_edges.symmetric_difference(all_edge_ids)})"""

    # --- Rebuild nodes ---
    old_nodes_by_id = {n["node_id"]: n for n in nodes}
    new_nodes: dict[NodeId_int, StreetNode] = {}
    for old_id, new_id in old_to_new_node.items():
        old = old_nodes_by_id[old_id]
        new_nodes[new_id] = StreetNode(
            node_id=new_id,
            coord=old["coord"],
            degree=len(adjacency[old_id]),
        )

    # --- Rebuild edges ---
    old_edges_by_id = {e["edge_id"]: e for e in edges}
    new_edges: dict[EdgeId_int, StreetEdge] = {}
    for old_id, new_id in old_to_new_edge.items():
        old = old_edges_by_id[old_id]
        u_new = old_to_new_node[old["node_ids"][0]]
        v_new = old_to_new_node[old["node_ids"][1]]
        new_edges[new_id] = StreetEdge(
            edge_id=new_id,
            node_ids=(u_new, v_new),
            type=old["type"],
        )

    node_list: list[StreetNode] = list(new_nodes.values())
    nodes_by_id: dict[int, StreetNode] = {n["node_id"]: n for n in node_list}

    return node_list, list(new_edges.values()), nodes_by_id, old_to_new_node


def prune_dead_ends(
        nodes: list[StreetNode],
        edges: list[StreetEdge],
        valid_dead_ends: set[NodeId_int],
) -> tuple[list[StreetNode], list[StreetEdge]]:
    """
    Iteratively removes dead ends (degree <= 1) that are not in `valid_dead_ends`.

    Removing a leaf can turn its neighbor into a new leaf, so whole branches are
    peeled back until they hit a junction (degree >= 3 after pruning), a cycle,
    or a protected node. Isolated nodes (degree 0) not in the set are removed too.

    IDs are kept unchanged; run dfs_renumber afterwards for compact numbering.
    """
    node_ids = {n["node_id"] for n in nodes}
    unknown = valid_dead_ends - node_ids
    assert not unknown, f"valid_dead_ends contains unknown node ids: {unknown}"

    # --- Adjacency (same convention as dfs_renumber: self-loops count twice) ---
    adjacency: dict[NodeId_int, list[tuple[NodeId_int, EdgeId_int]]] = defaultdict(list)
    for edge in edges:
        u, v = edge["node_ids"]
        adjacency[u].append((v, edge["edge_id"]))
        adjacency[v].append((u, edge["edge_id"]))

    degree: dict[NodeId_int, int] = {nid: len(adjacency[nid]) for nid in node_ids}

    def is_prunable(nid: NodeId_int) -> bool:
        return nid not in valid_dead_ends and nid not in removed_nodes and degree[nid] <= 1

    removed_nodes: set[NodeId_int] = set()
    removed_edges: set[EdgeId_int] = set()

    queue = deque(nid for nid in node_ids if nid not in valid_dead_ends and degree[nid] <= 1)

    # --- Peel leaves ---
    while queue:
        nid = queue.popleft()
        if not is_prunable(nid):  # state may have changed since it was queued
            continue

        removed_nodes.add(nid)
        for neighbor_id, edge_id in adjacency[nid]:
            if edge_id in removed_edges:
                continue
            removed_edges.add(edge_id)
            degree[nid] -= 1
            degree[neighbor_id] -= 1
            if is_prunable(neighbor_id):
                queue.append(neighbor_id)

    # --- Rebuild with updated degrees ---
    new_nodes = [
        StreetNode(node_id=n["node_id"], coord=n["coord"], degree=degree[n["node_id"]])
        for n in nodes
        if n["node_id"] not in removed_nodes
    ]
    new_edges = [e for e in edges if e["edge_id"] not in removed_edges]

    return new_nodes, new_edges
