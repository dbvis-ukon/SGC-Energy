import math
from collections import deque
from typing import Optional

from pyproj import Transformer

from app.processing.data_clustered_graph.abstract_graph import AbsNode, AbsEdge
from app.processing.data_parsing.grid.grid_types.graph_types import NodeId_int, EdgeId_int


def _coords_list(coords) -> list:
    # Recursively convert tuples → lists
    if isinstance(coords, (list, tuple)):
        return [_coords_list(c) for c in coords]
    return coords


def _geom_to_path(geom, *, include_holes=True, round_decimals: Optional[int] = None) -> list[list[float]]:
    if geom is None or geom.is_empty:
        return []

    t = geom.geom_type

    def _round_pairs(pairs):
        if round_decimals is None:
            return [[x, y] for x, y in pairs]
        return [[round(x, round_decimals), round(y, round_decimals)] for x, y in pairs]

    if t == "Point":
        return _round_pairs([(geom.x, geom.y)])  # single vertex as a 1-length path
    if t in ("LineString", "LinearRing"):
        return _round_pairs(list(geom.coords))
    if t == "Polygon":
        outer = _round_pairs(list(geom.exterior.coords))
        if not include_holes:
            return [outer]
        holes = [_round_pairs(list(r.coords)) for r in geom.interiors]
        return [outer] + holes  # if you want to keep holes, your TS type should allow nested rings

    return []


def project_nodes(nodes: list[AbsNode], transformer: Transformer):
    transformed_nodes = []

    for record in nodes:
        x, y = record["coord"]
        lon, lat = transformer.transform(x, y)
        transformed_nodes.append({
            **record,
            "coord": (lon, lat),
        })

    return transformed_nodes


def build_parallel_networks(
        nodes: list[AbsNode],
        edges: list[AbsEdge],
        start_node_id: NodeId_int,
        offset: float = 1.0,
) -> dict[str, tuple[list[AbsNode], list[AbsEdge]]]:
    """
    Traverse the graph with BFS to orient edges consistently.
    For each edge, build parallel nodes/edges on left and right side.
    Returns dict with 'left' and 'right' lists.
    """
    node_map: dict[NodeId_int, AbsNode] = {n["node_id"]: n for n in nodes}

    # Build adjacency
    adj: dict[NodeId_int, set[NodeId_int]] = {}
    for e in edges:
        u, v = e["node_ids"]
        adj.setdefault(u, set()).add(v)
        adj.setdefault(v, set()).add(u)

    visited_edges: set[EdgeId_int] = set()
    visited_nodes: set[NodeId_int] = {start_node_id}
    q = deque([start_node_id])

    next_node_id = max(n["node_id"] for n in nodes) + 1
    next_edge_id = max(e["edge_id"] for e in edges) + 1

    num_nodes = len(nodes)
    num_edges = len(edges)

    left_nodes: list[AbsNode] = []
    right_nodes: list[AbsNode] = []
    left_edges: list[AbsEdge] = []
    right_edges: list[AbsEdge] = []

    while q:
        u = q.popleft()
        for v in adj.get(u, []):
            # find original edge
            edge = next(
                (e for e in edges if set(e["node_ids"]) == {u, v}),
                None
            )
            if edge is None or edge["edge_id"] in visited_edges:
                continue

            visited_edges.add(edge["edge_id"])

            if v not in visited_nodes:
                visited_nodes.add(v)
                q.append(v)

            # orient edge as (u -> v)
            x1, y1 = node_map[u]["coord"]
            x2, y2 = node_map[v]["coord"]

            dx, dy = (x2 - x1, y2 - y1)
            length = math.hypot(dx, dy)
            if length == 0:
                # print("oh no! this one we can't project!")
                n_src_left = AbsNode(node_id=next_node_id, name=f"{u}_L", coord=(x1, y1),
                                     grid_node_id=None)  # """NodeId_int(u + num_nodes)"""
                next_node_id += 1
                n_tgt_left = AbsNode(node_id=next_node_id, name=f"{v}_L", coord=(x2, y2),
                                     grid_node_id=None)  # """NodeId_int(v + num_nodes)"""
                next_node_id += 1
                left_nodes.extend([n_src_left, n_tgt_left])
                e_left = AbsEdge(edge_id=EdgeId_int(edge["edge_id"] + num_edges),
                                 node_ids=(n_src_left["node_id"], n_tgt_left["node_id"]))
                left_edges.append(e_left)

                n_src_right = AbsNode(node_id=next_node_id, name=f"{u}_R", coord=(x1, y1),
                                      grid_node_id=None)  # """NodeId_int(u + (2 * num_nodes))"""
                next_node_id += 1
                n_tgt_right = AbsNode(node_id=next_node_id, name=f"{v}_R", coord=(x2, y2),
                                      grid_node_id=None)  # """NodeId_int(v + (2 * num_nodes))"""
                next_node_id += 1
                right_nodes.extend([n_src_right, n_tgt_right])
                e_right = AbsEdge(edge_id=EdgeId_int(edge["edge_id"] + (2 * num_edges)),
                                  node_ids=(n_src_right["node_id"], n_tgt_right["node_id"]))
                right_edges.append(e_right)
                continue

            # unit perpendicular (left of u->v)
            ux, uy = -dy / length, dx / length

            # left side
            src_left = (x1 + offset * ux, y1 + offset * uy)
            tgt_left = (x2 + offset * ux, y2 + offset * uy)
            n_src_left = AbsNode(node_id=next_node_id, name=f"{u}_L", coord=src_left,
                                 grid_node_id=None)  # """NodeId_int(u + num_nodes)"""
            next_node_id += 1
            n_tgt_left = AbsNode(node_id=next_node_id, name=f"{v}_L", coord=tgt_left,
                                 grid_node_id=None)  # """NodeId_int(v + num_nodes)"""
            next_node_id += 1
            left_nodes.extend([n_src_left, n_tgt_left])
            e_left = AbsEdge(edge_id=EdgeId_int(edge["edge_id"] + num_edges),
                             node_ids=(n_src_left["node_id"], n_tgt_left["node_id"]))
            left_edges.append(e_left)

            # right side
            src_right = (x1 - offset * ux, y1 - offset * uy)
            tgt_right = (x2 - offset * ux, y2 - offset * uy)
            n_src_right = AbsNode(node_id=next_node_id, name=f"{u}_R", coord=src_right,
                                  grid_node_id=None)  # """NodeId_int(u + (2 * num_nodes))"""
            next_node_id += 1
            n_tgt_right = AbsNode(node_id=next_node_id, name=f"{v}_R", coord=tgt_right,
                                  grid_node_id=None)  # """NodeId_int(v + (2 * num_nodes))"""
            next_node_id += 1
            right_nodes.extend([n_src_right, n_tgt_right])
            e_right = AbsEdge(edge_id=EdgeId_int(edge["edge_id"] + (2 * num_edges)),
                              node_ids=(n_src_right["node_id"], n_tgt_right["node_id"]))
            right_edges.append(e_right)

    return {
        "left": (left_nodes, left_edges),
        "right": (right_nodes, right_edges),
    }
