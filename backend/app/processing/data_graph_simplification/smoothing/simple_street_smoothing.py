from collections import defaultdict
from typing import Callable

import numpy as np
import shapely
from geopandas.sindex import SpatialIndex
from shapely import LineString

from app.data_models.base_data_types import NodeId_int, EdgeId_int, NodePairIds
from app.processing.data_graph_simplification.graph_helper.graph_helper import get_sorted_node_pair_ids, \
    get_node_to_edge_map, build_segment_graph
from app.processing.data_graph_simplification.simple_street_types import StreetNode, StreetEdge, SegmentEdge


def get_segment_node_chain(
        segment_edge: SegmentEdge,
        edges_by_id: dict[EdgeId_int, StreetEdge],
) -> list[NodeId_int]:
    """Ordered node ids of a segment, from its first node to its second."""
    start, _end = segment_edge["node_ids"]
    remaining = set(segment_edge["edge_ids"])

    node_to_edges: dict[NodeId_int, list[EdgeId_int]] = defaultdict(list)
    for eid in remaining:
        a, b = edges_by_id[eid]["node_ids"]
        node_to_edges[a].append(eid)
        node_to_edges[b].append(eid)

    chain = [start]
    curr = start
    while remaining:
        eid = next(e for e in node_to_edges[curr] if e in remaining)
        remaining.remove(eid)
        a, b = edges_by_id[eid]["node_ids"]
        curr = b if a == curr else a
        chain.append(curr)
    return chain


def constrained_douglas_peucker(
        points: np.ndarray,
        tolerance: float,
        is_valid_chord: Callable[[int, int], bool],
) -> list[int]:
    """Douglas-Peucker that only accepts chords passing is_valid_chord. Returns kept indices."""
    n = len(points)
    keep = {0, n - 1}
    stack = [(0, n - 1)]

    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue

        p0, p1 = points[i], points[j]
        inner = points[i + 1:j]
        d = p1 - p0
        length_sq = float(d @ d)
        if length_sq < 1e-12:
            dists = np.linalg.norm(inner - p0, axis=1)  # closed loop: distance to the start
        else:
            t = np.clip(((inner - p0) @ d) / length_sq, 0.0, 1.0)
            dists = np.linalg.norm(inner - (p0 + t[:, None] * d), axis=1)

        k = i + 1 + int(np.argmax(dists))
        if dists.max() <= tolerance and is_valid_chord(i, j):
            continue

        keep.add(k)
        stack.append((i, k))
        stack.append((k, j))

    return sorted(keep)


def smooth_street_network(
        street_nodes: list[StreetNode],
        street_edges: list[StreetEdge],
        nodes_by_id: dict[NodeId_int, StreetNode],
        building_spatial_index: SpatialIndex,
        tolerance: float = 1.0,  # meters
        eps: float = 1e-6,
) -> tuple[list[StreetNode], list[StreetEdge], dict[NodeId_int, StreetNode]]:
    """
    Remove superfluous degree-2 nodes per segment (between junctions, dead ends and type changes)
    with a Douglas-Peucker that rejects chords hitting buildings or other street edges.
    Junctions are never moved, no new nodes are created.
    Input and output have the same shape as the result of simplify_street_network.
    """
    # ---- local state, built from the input (the input edges are not modified)
    edges_by_id: dict[EdgeId_int, StreetEdge] = {e["edge_id"]: e for e in street_edges}
    curr_edge_ids: set[EdgeId_int] = set(edges_by_id)
    node_pair_to_street_edge: dict[NodePairIds, EdgeId_int] = {
        get_sorted_node_pair_ids(e["node_ids"]): e["edge_id"] for e in street_edges
    }
    next_edge_id = max(edges_by_id, default=-1) + 1

    # ---- segments between junctions, dead ends and type changes
    node_to_edge_map, dead_ends, junctions = get_node_to_edge_map(curr_edge_ids, nodes_by_id, edges_by_id)
    type_change_nodes = {
        nid for nid, eids in node_to_edge_map.items()
        if len({edges_by_id[e]["type"] for e in eids}) > 1
    }
    break_nodes = dead_ends | junctions | type_change_nodes
    segment_edges, _ = build_segment_graph(node_to_edge_map, break_nodes, edges_by_id, set())

    # ---- static index over the input edges for the crossing check
    edge_id_list = list(curr_edge_ids)
    edge_lines = [
        LineString([nodes_by_id[a]["coord"], nodes_by_id[b]["coord"]])
        for a, b in (edges_by_id[eid]["node_ids"] for eid in edge_id_list)
    ]
    edge_tree = shapely.STRtree(edge_lines)

    removed_nodes = 0

    for segment in segment_edges.values():
        if len(segment["edge_ids"]) < 2:
            continue  # single edge, nothing to simplify

        chain = get_segment_node_chain(segment, edges_by_id)
        points = np.asarray([nodes_by_id[nid]["coord"] for nid in chain], dtype=float)
        segment_edge_set = set(segment["edge_ids"])

        def is_valid_chord(i: int, j: int) -> bool:
            u, v = chain[i], chain[j]
            if u == v:
                return False  # would close a loop to zero length

            # an edge u-v outside this segment exists already -> would collapse a cycle
            existing = node_pair_to_street_edge.get(get_sorted_node_pair_ids((u, v)))
            if existing is not None and existing in curr_edge_ids and existing not in segment_edge_set:
                return False

            chord = LineString([points[i], points[j]])
            if len(building_spatial_index.query(chord, predicate="intersects")) > 0:
                return False

            # other edges may only touch the chord at its own endpoints
            endpoints = shapely.MultiPoint([points[i], points[j]]).buffer(eps)
            for k in edge_tree.query(chord, predicate="intersects"):
                eid = edge_id_list[k]
                if eid in segment_edge_set or eid not in curr_edge_ids:
                    continue
                if not chord.intersection(edge_lines[k]).difference(endpoints).is_empty:
                    return False

            return True

        kept = constrained_douglas_peucker(points, tolerance, is_valid_chord)
        if len(kept) == len(chain):
            continue

        # replace the segment's edges by edges between the kept nodes
        edge_type = edges_by_id[segment["edge_ids"][0]]["type"]
        for eid in segment_edge_set:
            curr_edge_ids.discard(eid)
            node_pair_to_street_edge.pop(get_sorted_node_pair_ids(edges_by_id[eid]["node_ids"]), None)

        for a_idx, b_idx in zip(kept[:-1], kept[1:]):
            node_pair_ids = get_sorted_node_pair_ids((chain[a_idx], chain[b_idx]))
            new_id = EdgeId_int(next_edge_id)
            next_edge_id += 1
            edges_by_id[new_id] = StreetEdge(edge_id=new_id, node_ids=node_pair_ids, type=edge_type)
            node_pair_to_street_edge[node_pair_ids] = new_id
            curr_edge_ids.add(new_id)

        removed_nodes += len(chain) - len(kept)

    print(f"smoothing removed {removed_nodes} node(s)")

    # ---- output in the same shape as the input
    out_edges = [edges_by_id[eid] for eid in sorted(curr_edge_ids)]
    used_node_ids = {nid for e in out_edges for nid in e["node_ids"]}
    out_nodes = [node for node in street_nodes if node["node_id"] in used_node_ids]

    return out_nodes, out_edges, nodes_by_id
