from collections import defaultdict
from typing import cast

from shapely import Polygon
from shapely.geometry.base import BaseGeometry

from app.processing.data_graph_simplification.graph_helper import get_node_to_edge_map, build_abstract_graph, \
    bfs_shortest_path
from app.processing.data_graph_simplification.street_helper_types import StreetNode, StreetEdge, AbstractEdge
from app.processing.data_matching.plots.cleaned_building_types import CleanPlotData, CleanBuildingData
from app.processing.data_parsing.grid.grid_types.graph_types import NodeId_int, EdgeId_int, Coord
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

street_color_map = {
    'primary': "#ff7f0e",
    'secondary': "#2ca02c",
    'tertiary': "#d62728",
    'living_street': "#1f77b4",
    'residential': "#9467bd",
    'service': "#8c564b",
    'cycleway': "#e377c2",
    'track': "#7f7f7f",
    'path': "#7f7f7f",
    'footway': "#7f7f7f",
    'pedestrian': "#a55194",
    'unclassified': "#393b79",
}


def simplify_street_network(
        plots_data: list[CleanPlotData],
        building_data: list[CleanBuildingData],
        osm_nodes: list[OSMNode],
        osm_edges: list[OSMEdge]
):
    polygons: list[Polygon] = []

    # used as a copy structure, so we don't destroy the original for reference, also reset nodes junction prop
    nodes_by_id: dict[NodeId_int, StreetNode] = {
        node["node_id"]: cast(StreetNode, cast(object, {**node, "degree": -1}))  # thanks static type checking!
        for node in osm_nodes
    }
    edges_by_id: dict[EdgeId_int, StreetEdge] = {edge["edge_id"]: edge for edge in osm_edges}

    edge_category_map: dict[str, list[EdgeId_int]] = defaultdict(list)
    filtered_plots: list[BaseGeometry] = []
    street_types = set()

    for plot in plots_data:

        if plot['meta']['use'] in WANTED_STREET_PLOT_TYPES:
            filtered_plots.append(plot["model"])

    for street in osm_edges:
        curr_edge_id = street["edge_id"]

        curr_street_type = street["type"]
        edge_category_map[curr_street_type].append(curr_edge_id)
        street_types.add(curr_street_type)

    curr_edge_ids: set[EdgeId_int] = set()
    cycle_edge_ids: set[EdgeId_int] = set()
    node_list: list[OSMNode] = []

    # helper maps for mergers, initially pointing to itself
    node_old_to_new_map: dict[NodeId_int, NodeId_int] = {node_id: node_id for node_id in nodes_by_id.keys()}
    node_new_to_old_map: dict[NodeId_int, NodeId_int] = {node_id: node_id for node_id in nodes_by_id.keys()}

    for street_type in WANTED_STREET_TYPES[:2]:
        print(street_type)

        # current sub graph, can be highly disconnected! Just add new edges from current street type
        curr_edge_ids.update(set(edge_category_map[street_type]))

        if len(curr_edge_ids) > 0:
            node_list, cycle_edge_ids, polygons, nodes_by_id = simplify_graph(curr_edge_ids, nodes_by_id, edges_by_id,
                                                                              node_old_to_new_map,
                                                                              node_new_to_old_map)

    # print(filtered_plots)
    # print(street_types)
    return filtered_plots, node_list, [edges_by_id[edge_id] for edge_id in cycle_edge_ids], polygons, nodes_by_id


def simplify_graph(
        curr_edge_ids: set[EdgeId_int],
        nodes_by_id: dict[NodeId_int, StreetNode],
        street_edges_by_id: dict[EdgeId_int, StreetEdge],
        node_old_to_new_map: dict[NodeId_int, NodeId_int],
        node_new_to_old_map: dict[NodeId_int, NodeId_int]
):
    polygons: list[Polygon] = []

    # first manual iteration setting everything up:
    node_to_edge_map, dead_ends, junctions = get_node_to_edge_map(curr_edge_ids, nodes_by_id, street_edges_by_id)

    # when adding new edges, look at existing junctions and dead ends and track new ones, we cna then derive new
    # edges being ones that contain at least one new junction!

    abstract_edges, node_to_abstract_edges = build_abstract_graph(node_to_edge_map, dead_ends, junctions,
                                                                  street_edges_by_id)
    # print(abstract_edges)
    # print(node_to_abstract_edges)

    known_cycles: set[frozenset[EdgeId_int]] = set()

    for edge_id, edge in abstract_edges.items():
        (u, v) = edge["node_ids"]
        path = bfs_shortest_path(u, v, edge_id, node_to_abstract_edges, abstract_edges)

        if path is not None:
            full_path: list[EdgeId_int] = path + [edge_id]
            new_cycle = frozenset(full_path)
            known_cycles.add(new_cycle)

    sorted_cycles = sorted(known_cycles, key=len)  # smallest first
    for cycle_abs_edge_ids in sorted_cycles:
        # if cycle doesn't contain a building:
        # check if all edges have the same type, if not remove the ones with the currently newest types

        cycle_junction_nodes = set()
        street_edges = []

        # take all streets edges from the abstract edges, forming a cycle
        for abs_edge_id in cycle_abs_edge_ids:
            curr_abs_edge = abstract_edges[abs_edge_id]
            street_edges.extend(curr_abs_edge["original_edge_ids"])
            cycle_junction_nodes.update(set(curr_abs_edge["node_ids"]))

        # Build adjacency map restricted to cycle edges
        adjacency: dict[NodeId_int, list[NodeId_int]] = defaultdict(list)
        for e_id in street_edges:
            a, b = street_edges_by_id[e_id]["node_ids"]
            adjacency[a].append(b)
            adjacency[b].append(a)

        # Validate it's a proper cycle — every node has exactly 2 neighbors
        assert all(len(neighbors) == 2 for neighbors in adjacency.values()), \
            "Invalid cycle: some node doesn't have exactly 2 neighbors!"

        # Traversal is just "go to the neighbor you didn't come from"
        start = next(iter(adjacency))
        ordered_node_ids = [start]
        prev = None

        while True:
            curr = ordered_node_ids[-1]
            next_node = next(n for n in adjacency[curr] if n != prev)
            if next_node == start:
                break
            ordered_node_ids.append(next_node)
            prev = curr

        assert len(ordered_node_ids) == len(street_edges), "Invalid cycle found by traversal!"

        coords: list[Coord] = [(nodes_by_id[nid]["coord"]) for nid in ordered_node_ids]

        polygon = Polygon(coords)  # Shapely auto-closes it (first == last not needed)
        polygons.append(polygon)

        new_mid_point = polygon.representative_point()

        new_street_node_id = NodeId_int(len(nodes_by_id))
        new_street_node = StreetNode(
            node_id=new_street_node_id,
            coord=(new_mid_point.x, new_mid_point.y),
            degree=len(cycle_junction_nodes),
        )
        nodes_by_id[new_street_node_id] = new_street_node

        # rewire to cycle_junction_ids, keeping connectivity and removing all other nodes
        for node_id in cycle_junction_nodes:
            new_street_edge_id = EdgeId_int(len(street_edges_by_id))
            new_street_edge = StreetEdge(
                edge_id=new_street_edge_id,
                node_ids=(new_street_node_id, node_id),
                type="new"
            )

            street_edges_by_id[new_street_edge_id] = new_street_edge

            new_abstract_edge_id = EdgeId_int(len(abstract_edges))
            new_abstract_edge = AbstractEdge(
                abstract_edge_id=new_abstract_edge_id,
                node_ids=(new_street_node_id, node_id),
                original_edge_ids=[new_street_edge_id]
            )

            abstract_edges[new_abstract_edge_id] = new_abstract_edge

        # remove old street_edges

        # remove old nodes

        break

    return [node for idx, node in nodes_by_id.items() if idx in junctions], [e_id for abs_edge in
                                                                             abstract_edges.values()
                                                                             for
                                                                             e_id in
                                                                             abs_edge[
                                                                                 "original_edge_ids"]], polygons, nodes_by_id

    # no return, curr_edge_ids get updated inplace as well as the maps!


def manual_filter(osm_nodes: list[OSMNode], osm_edges: list[OSMEdge]):
    edge_ids = {9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34,
                35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 53, 54, 55, 56, 57, 67, 68, 69, 70, 71, 72, 73, 74,
                79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 109, 110, 112,
                113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 145, 146, 147, 148, 157, 158, 165, 166, 167,
                168, 181, 182, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200, 201, 202, 203, 204, 205,
                208, 209, 210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 223, 224, 225, 226, 227, 228,
                229, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249,
                250, 251, 252, 253, 254, 255, 256, 257, 259, 260, 261, 262, 263, 264, 265, 266, 267, 268, 269, 270, 271,
                272, 278, 279, 280, 281, 282, 283, 284, 285, 286, 287, 288, 289, 290, 291, 292, 293, 294, 295, 296, 297,
                298, 299, 300, 301, 302, 303, 304, 305, 306, 307, 308, 309, 310, 312, 314, 315, 316, 317, 318, 319, 320,
                321, 322, 323, 324, 325, 326, 327, 328, 333, 334, 335, 336, 337, 339, 340, 341, 342, 343, 344, 345, 346,
                401, 402, 404, 405, 406, 407, 408, 409, 413, 414, 415, 416, 425, 431, 432, 433, 435, 436, 451, 452, 471,
                472, 473, 474, 475, 494, 504, 505, 506, 507, 508, 542, 543, 544, 545, 546, 547, 548}

    # print(sorted(list(set(edge_ids)), key=int))

    street_node_ids: set[NodeId_int] = set()
    street_edges: list[StreetEdge] = []
    for edge in osm_edges:
        if edge["edge_id"] not in edge_ids:
            continue
        street_edges.append(edge)
        street_node_ids.update([n_id for n_id in edge["node_ids"]])

    street_nodes: list[StreetNode] = [cast(StreetNode, cast(object, {**node, "degree": -1})) for node in osm_nodes if
                                      node["node_id"] in street_node_ids]

    return street_nodes, street_edges


def dfs_renumber(
        nodes: list[StreetNode],
        edges: list[StreetEdge],
) -> tuple[list[StreetNode], list[StreetEdge], dict[int, StreetNode]]:
    """
    DFS-based renumbering of nodes and edges.

    Traverses the graph depth-first, assigning new IDs in traversal order —
    so consecutive numbers tend to follow chains, aiding visual orientation.

    Returns:
        (new_nodes, new_edges, is_fully_connected)
        is_fully_connected: True if every node was reachable from the start node.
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
            old_to_new_edge[via_edge_id] = edge_counter
            edge_counter += 1

        if node_id in visited_nodes:
            continue  # node already numbered, but edge above is now claimed

        visited_nodes.add(node_id)
        old_to_new_node[node_id] = node_counter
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
    edges: {all_edge_ids.symmetric_difference(all_edge_ids)})"""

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

    return node_list, list(new_edges.values()), nodes_by_id
