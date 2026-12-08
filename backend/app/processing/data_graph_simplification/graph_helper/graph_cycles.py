from collections import defaultdict, Counter

import shapely
from geopandas.sindex import SpatialIndex
from shapely import Polygon, unary_union

from app.data_models.base_data_types import EdgeId_int, NodeId_int, Coord2D
from app.processing.data_graph_simplification.graph_helper.graph_helper import bfs_shortest_path
from app.processing.data_graph_simplification.simple_street_types import SegmentEdge, StreetNode, StreetEdge, CycleInfo, \
    CycleCluster


def get_cycles(
        segment_edges: dict[EdgeId_int, SegmentEdge],
        node_to_segment_edges: dict[NodeId_int, list[EdgeId_int]]
):
    known_cycles: set[frozenset[EdgeId_int]] = set()

    for segment_edge_id, segment_edge in segment_edges.items():
        # shortest path between the edges two nodes, that doesn't use the current edge
        (u, v) = segment_edge["node_ids"]

        if u == v:
            # happens in roundabout, the segment hits itself
            path = []
        else:
            path = bfs_shortest_path(u, v, segment_edge_id, node_to_segment_edges, segment_edges)

        if path is not None:
            # if we have a path we know it's a cycle and with the shortest we have a stable set
            full_path: list[EdgeId_int] = path + [segment_edge_id]
            # print(full_path)
            new_cycle = frozenset(full_path)
            known_cycles.add(new_cycle)

    return sorted(known_cycles, key=len)  # smallest first


def get_cycle_polygon(
        nodes_by_id: dict[NodeId_int, StreetNode],
        edges_by_id: dict[EdgeId_int, StreetEdge],
        segment_edges: dict[EdgeId_int, SegmentEdge],
        cycle_edge_segment_ids: set[EdgeId_int],
):
    new_ids: list[EdgeId_int] = []
    cycle_junction_nodes = set()
    cycle_edges = []

    for segment_edge_id in cycle_edge_segment_ids:
        curr_segment_edge = segment_edges[segment_edge_id]
        cycle_edges.extend(curr_segment_edge["edge_ids"])
        cycle_junction_nodes.update(set(curr_segment_edge["node_ids"]))
        if curr_segment_edge["is_new"]:
            new_ids.append(curr_segment_edge["segment_edge_id"])

    # Build adjacency map restricted to cycle edges
    adjacency: dict[NodeId_int, list[NodeId_int]] = defaultdict(list)
    for e_id in cycle_edges:
        a, b = edges_by_id[e_id]["node_ids"]
        adjacency[a].append(b)
        adjacency[b].append(a)

    # print(adjacency)
    # print(cycle_edges)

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

    assert len(ordered_node_ids) == len(cycle_edges), "Invalid cycle found by traversal!"
    coords: list[Coord2D] = [(nodes_by_id[nid]["coord"]) for nid in ordered_node_ids]

    # Shapely auto-closes it (first == last not needed)
    return Polygon(coords), cycle_junction_nodes, cycle_edges, new_ids


def collect_cycle_infos(
        sorted_cycles,
        nodes_by_id: dict[NodeId_int, StreetNode],
        edges_by_id: dict[EdgeId_int, StreetEdge],
        segment_edges,
        building_spatial_index: SpatialIndex,
) -> list[CycleInfo]:
    cycle_infos: list[CycleInfo] = []

    for index, cycle_segment_ids in enumerate(sorted_cycles):
        polygon, junctions, cycle_edges, _new_ids = get_cycle_polygon(
            nodes_by_id, edges_by_id, segment_edges, cycle_segment_ids
        )

        if not polygon.is_valid:
            # CRITICAL AREA: graph cycles are not guaranteed to be planar faces. OSM can contain
            # crossing ways without a shared node (mapping errors, but also bridges/tunnels).
            # We only repair the polygon here, the graph stays untouched since the region is
            # replaced by a new path anyway. If other obstacles than buildings (water, rail, ...)
            # or levels (bridge/tunnel/layer) matter later, the collapsible check needs to know them.
            repaired = shapely.make_valid(polygon)
            parts = getattr(repaired, "geoms", [repaired])
            polygon = unary_union([g for g in parts if g.geom_type in ("Polygon", "MultiPolygon")])

        if polygon.geom_type != "Polygon":
            print(f"cycle {index} is {polygon.geom_type} after repair, edges {sorted(cycle_edges)}")
            collapsible = False
        else:
            collapsible = len(building_spatial_index.query(polygon, predicate="intersects")) == 0

        cycle_infos.append(CycleInfo(
            index=index,
            segment_edge_ids=set(cycle_segment_ids),
            polygon=polygon,
            junction_node_ids=set(junctions),
            edge_ids=set(cycle_edges),
            collapsible=collapsible,
        ))

    return cycle_infos


def build_cluster(polygon: Polygon, members: list[CycleInfo], segment_edges) -> CycleCluster:
    segment_counts = Counter(sid for c in members for sid in c["segment_edge_ids"])
    boundary_sids = {sid for sid, n in segment_counts.items() if n == 1}
    internal_sids = set(segment_counts) - boundary_sids

    edge_ids: set[EdgeId_int] = set()
    boundary_edge_ids: set[EdgeId_int] = set()
    for sid in segment_counts:
        seg_edge_ids = set(segment_edges[sid]["edge_ids"])
        edge_ids |= seg_edge_ids
        if sid in boundary_sids:
            boundary_edge_ids |= seg_edge_ids

    return CycleCluster(
        cycle_indices=[c["index"] for c in members],
        polygon=polygon,
        segment_edge_ids=set(segment_counts),
        boundary_segment_edge_ids=boundary_sids,
        internal_segment_edge_ids=internal_sids,
        edge_ids=edge_ids,
        boundary_edge_ids=boundary_edge_ids,
        junction_node_ids=set().union(*(c["junction_node_ids"] for c in members)),
    )


def cluster_cycles(cycle_infos: list[CycleInfo], segment_edges) -> list[CycleCluster]:
    collapsible = [c for c in cycle_infos if c["collapsible"]]
    by_index = {c["index"]: c for c in collapsible}

    # union-find over cycles that share a segment edge
    parent = {i: i for i in by_index}

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i: int, j: int):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[rj] = ri

    segment_to_cycles: dict[int, list[int]] = defaultdict(list)
    for c in collapsible:
        for sid in c["segment_edge_ids"]:
            segment_to_cycles[sid].append(c["index"])

    for cycle_indices in segment_to_cycles.values():
        for other in cycle_indices[1:]:
            union(cycle_indices[0], other)

    groups: dict[int, list[CycleInfo]] = defaultdict(list)
    for c in collapsible:
        groups[find(c["index"])].append(c)

    clusters: list[CycleCluster] = []
    for members in groups.values():
        polygon = unary_union([c["polygon"] for c in members])

        if polygon.geom_type == "Polygon":
            clusters.append(build_cluster(polygon, members, segment_edges))
            continue

        # members share segments but their areas only touch: one cluster per connected part
        print(f"cluster {[c['index'] for c in members]} is {polygon.geom_type}, splitting by part")
        for part in getattr(polygon, "geoms", []):
            if part.geom_type != "Polygon":
                continue
            part_members = [c for c in members if part.contains(c["polygon"].representative_point())]
            if part_members:
                clusters.append(build_cluster(part, part_members, segment_edges))

    return clusters
