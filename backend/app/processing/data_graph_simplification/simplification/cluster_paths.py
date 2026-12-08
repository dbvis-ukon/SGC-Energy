from collections import defaultdict, Counter

import numpy as np
from shapely import Polygon, LineString, Point
from shapely.geometry.base import BaseGeometry

from app.data_models.base_data_types import NodeId_int, EdgeId_int, NodePairIds
from app.local_logging import PRINT_WARN, PRINT_RESET
from app.processing.data_graph_simplification.graph_helper.graph_helper import dijkstra_paths_from_root, \
    get_sorted_node_pair_ids
from app.processing.data_graph_simplification.simple_street_types import VoronoiGraph, StreetNode, ClusterPaths, \
    CycleCluster, StreetEdge, IdAllocator


def connect_junctions_to_graph(
        voronoi_graph: VoronoiGraph,
        attachment_ids: set[NodeId_int],
        nodes_by_id: dict[NodeId_int, StreetNode],
        polygon: BaseGeometry,
        max_candidates: int = 20,
) -> tuple[np.ndarray, list[tuple[int, int]], dict[NodeId_int, int]]:
    coords = voronoi_graph["node_coords"]
    edges = list(voronoi_graph["edges"])
    junction_coords: list[np.ndarray] = []
    junction_to_node: dict[NodeId_int, int] = {}

    for nid in sorted(attachment_ids):
        j = np.asarray(nodes_by_id[nid]["coord"], dtype=float)
        order = np.argsort(np.linalg.norm(coords - j, axis=1))

        # nearest inner node whose connector stays inside the polygon
        target = None
        for idx in order[:max_candidates]:
            if polygon.covers(LineString([j, coords[idx]])):
                target = int(idx)
                break
        if target is None:
            target = int(order[0])
            print(f"{PRINT_WARN} warning: connector of junction {nid} leaves the cluster polygon {PRINT_RESET}")

        junction_index = len(coords) + len(junction_coords)
        junction_to_node[nid] = junction_index
        junction_coords.append(j)
        edges.append((junction_index, target))

    all_coords = np.vstack([coords, *junction_coords]) if junction_coords else coords
    return all_coords, edges, junction_to_node


def find_cluster_paths(
        node_coords: np.ndarray,
        edges: list[tuple[int, int]],
        junction_to_node: dict[NodeId_int, int],
) -> ClusterPaths:
    junction_nodes = list(junction_to_node.values())
    root = junction_nodes[0]

    paths = dijkstra_paths_from_root(root, junction_nodes[1:], node_coords, edges)

    kept_edge_ids: set[int] = set()
    for target, path in paths.items():
        if path is None:
            print(f"{PRINT_WARN} warning: no inner path between node {root} and {target} {PRINT_RESET}")
            continue
        kept_edge_ids.update(path)

    # compact: keep only the nodes used by the kept edges
    kept_edges = [edges[i] for i in sorted(kept_edge_ids)]
    used = sorted({n for e in kept_edges for n in e} | set(junction_nodes))
    old_to_new = {old: new for new, old in enumerate(used)}

    return ClusterPaths(
        node_coords=node_coords[used],
        edges=[(old_to_new[a], old_to_new[b]) for a, b in kept_edges],
        junction_to_node={nid: old_to_new[idx] for nid, idx in junction_to_node.items()},
    )


def extract_polylines(
        edges: list[tuple[int, int]],
        keep_nodes: set[int],
) -> list[list[int]]:
    """Split a tree into node index chains between nodes with degree != 2 (plus keep_nodes)."""
    adjacency: dict[int, list[int]] = defaultdict(list)
    for a, b in edges:
        adjacency[a].append(b)
        adjacency[b].append(a)

    break_nodes = {n for n, nbs in adjacency.items() if len(nbs) != 2} | keep_nodes

    visited: set[frozenset[int]] = set()
    polylines: list[list[int]] = []

    for start in break_nodes:
        for first in adjacency[start]:
            if frozenset((start, first)) in visited:
                continue
            visited.add(frozenset((start, first)))

            chain = [start]
            prev, curr = start, first
            while curr not in break_nodes:
                chain.append(curr)
                nxt = next(n for n in adjacency[curr] if n != prev)
                visited.add(frozenset((curr, nxt)))
                prev, curr = curr, nxt
            chain.append(curr)
            polylines.append(chain)

    return polylines


def ensure_center_point(line: LineString, simplified: LineString, polygon: Polygon) -> LineString:
    """If simplification collapsed the line to a single edge, add a point at the middle of the raw line."""
    if len(simplified.coords) > 2:
        return simplified

    start, end = simplified.coords[0], simplified.coords[-1]

    # preferred: exact arc-length midpoint of the raw center line
    mid = line.interpolate(0.5, normalized=True)
    candidate = LineString([start, (mid.x, mid.y), end])
    if polygon.covers(candidate):
        return candidate

    # fallback: raw vertices, ordered by how close they are to the middle
    raw = list(line.coords)[1:-1]
    raw.sort(key=lambda p: abs(line.project(Point(p), normalized=True) - 0.5))
    for p in raw:
        candidate = LineString([start, p, end])
        if polygon.covers(candidate):
            return candidate

    return line  # raw chain is inside by construction


def simplify_cluster_paths(
        cluster_paths: ClusterPaths,
        polygon: BaseGeometry,
        tolerance: float = 1.5,  # meters
        min_tolerance: float = 0.1,
) -> ClusterPaths:
    coords = cluster_paths["node_coords"]
    junction_nodes = set(cluster_paths["junction_to_node"].values())
    polylines = extract_polylines(cluster_paths["edges"], junction_nodes)

    new_coords: list[np.ndarray] = []
    break_to_new: dict[int, int] = {}
    new_edges: list[tuple[int, int]] = []

    def add_node(xy: np.ndarray) -> int:
        new_coords.append(np.asarray(xy, dtype=float))
        return len(new_coords) - 1

    def break_index(old: int) -> int:
        # break nodes are shared between polylines, so add them only once
        if old not in break_to_new:
            break_to_new[old] = add_node(coords[old])
        return break_to_new[old]

    for chain in polylines:
        line = LineString(coords[chain])

        tol = tolerance
        simplified = line.simplify(tol, preserve_topology=False)
        while not polygon.covers(simplified) and tol > min_tolerance:
            tol /= 2
            simplified = line.simplify(tol, preserve_topology=False)
        if not polygon.covers(simplified):
            simplified = line  # keep raw chain, it is inside by construction

        simplified = ensure_center_point(line, simplified, polygon)

        pts = np.asarray(simplified.coords)

        # douglas-peucker keeps first and last point, so these are the break nodes
        prev_idx = break_index(chain[0])
        for p in pts[1:-1]:
            idx = add_node(p)
            new_edges.append((prev_idx, idx))
            prev_idx = idx
        new_edges.append((prev_idx, break_index(chain[-1])))

    return ClusterPaths(
        node_coords=np.vstack(new_coords) if new_coords else np.empty((0, 2)),
        edges=new_edges,
        junction_to_node={nid: break_index(old) for nid, old in cluster_paths["junction_to_node"].items()},
    )


def emit_cluster_paths(
        simplified_paths: ClusterPaths,
        cluster: CycleCluster,
        attachment_ids: set[NodeId_int],
        edge_type: str,
        nodes_by_id: dict[NodeId_int, StreetNode],
        edges_by_id: dict[EdgeId_int, StreetEdge],
        node_pair_to_street_edge: dict[NodePairIds, EdgeId_int],
        curr_edge_ids: set[EdgeId_int],
        ids: IdAllocator,
        node_snap_edges: dict[NodeId_int, set[EdgeId_int]],
        edge_replacements: dict[EdgeId_int, set[EdgeId_int]],
) -> set[EdgeId_int]:
    coords = simplified_paths["node_coords"]

    # ---- nodes: junctions map to their existing ids, everything else gets a new global node
    index_to_node_id: dict[int, NodeId_int] = {
        idx: nid for nid, idx in simplified_paths["junction_to_node"].items()
    }
    degrees = Counter(n for edge in simplified_paths["edges"] for n in edge)

    for idx in range(len(coords)):
        if idx in index_to_node_id:
            continue
        nid = ids.node()
        nodes_by_id[nid] = StreetNode(
            node_id=nid,
            coord=(float(coords[idx][0]), float(coords[idx][1])),
            degree=degrees[idx],
        )
        index_to_node_id[idx] = nid

    # ---- edges
    new_edge_ids: set[EdgeId_int] = set()
    for a, b in simplified_paths["edges"]:
        u, v = index_to_node_id[a], index_to_node_id[b]
        if u == v:
            continue
        node_pair_ids = get_sorted_node_pair_ids((u, v))
        eid = ids.edge()
        edges_by_id[eid] = StreetEdge(edge_id=eid, node_ids=node_pair_ids, type=edge_type)
        node_pair_to_street_edge[node_pair_ids] = eid
        new_edge_ids.add(eid)

    # ---- remove replaced edges, remember what replaced them
    removed_node_ids: set[NodeId_int] = set()
    for eid in cluster["edge_ids"]:
        curr_edge_ids.discard(eid)
        edge_replacements[eid] = new_edge_ids
        removed_node_ids.update(edges_by_id[eid]["node_ids"])

    # ---- removed nodes snap onto the new path once a later street type references them
    for nid in removed_node_ids - attachment_ids:
        node_snap_edges[nid] = set(new_edge_ids)

    curr_edge_ids.update(new_edge_ids)
    return new_edge_ids
