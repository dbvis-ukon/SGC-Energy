import heapq
from collections import defaultdict, deque

import numpy as np
import shapely
from geopandas.sindex import SpatialIndex
from shapely import Point, LineString, unary_union

from app.data_models.base_data_types import NodePairIds, EdgeId_int, NodeId_int
from app.local_logging import PRINT_WARN, PRINT_RESET
from app.processing.data_graph_simplification.simple_street_types import StreetNode, StreetEdge, SegmentEdge, \
    IdAllocator
from app.processing.data_parsing.osm.osm_graph_types import OSMEdge

# per street type: max distance to a building wall (meters) and the fraction of the way's
# length that may run along walls before the way is dropped
BUILDING_HUG_FILTER: dict[str, dict[str, float]] = {
    'pedestrian': {'distance': 1.0, 'max_fraction': 0.7, 'min_length': 5.0},
    # 'footway':  {'distance': 1.0, 'max_fraction': 0.8, 'min_length': 5.0},
    # 'path':     {'distance': 1.0, 'max_fraction': 0.8, 'min_length': 5.0},
}


def get_sorted_node_pair_ids(node_pair: NodePairIds) -> NodePairIds:
    sorted_pair = sorted(node_pair)
    return sorted_pair[0], sorted_pair[1]


def resolve_edge_ids(
        edge_ids: set[EdgeId_int],
        curr_edge_ids: set[EdgeId_int],
        edge_replacements: dict[EdgeId_int, set[EdgeId_int]],
) -> set[EdgeId_int]:
    """Follow replacements until only edges remain that are currently part of the graph."""
    resolved: set[EdgeId_int] = set()
    seen: set[EdgeId_int] = set()
    stack = list(edge_ids)
    while stack:
        eid = stack.pop()
        if eid in seen:
            continue
        seen.add(eid)
        if eid in curr_edge_ids:
            resolved.add(eid)
        elif eid in edge_replacements:
            stack.extend(edge_replacements[eid])
    return resolved


def reconnect_removed_nodes(
        street_type: str,
        new_edge_ids: set[EdgeId_int],
        nodes_by_id: dict[NodeId_int, StreetNode],
        edges_by_id: dict[EdgeId_int, StreetEdge],
        node_pair_to_street_edge: dict[NodePairIds, EdgeId_int],
        curr_edge_ids: set[EdgeId_int],
        ids: IdAllocator,
        node_snap_edges: dict[NodeId_int, set[EdgeId_int]],
        edge_replacements: dict[EdgeId_int, set[EdgeId_int]],
        building_spatial_index: SpatialIndex,
        synthetic_edge_ids: set[EdgeId_int],
        vertex_snap_distance: float = 1.5,  # meters: connect to an existing node if the projection is this close
        on_edge_distance: float = 1e-3,  # meters: node lies on the edge itself, split at the node directly
        fallback_radius: float = 25.0,  # meters: search radius if no candidate edge survives
) -> int:
    """
    Reconnect nodes that were removed by a cluster collapse but are referenced by edges of the
    new street type. Each node is projected onto the closest current edge that replaced its old
    surroundings and connected via a short connector edge of the new street type.
    Connector edges are added to new_edge_ids. Returns the number of reconnected nodes.
    """
    referenced: set[NodeId_int] = set()
    for eid in new_edge_ids:
        referenced.update(edges_by_id[eid]["node_ids"])

    dangling = sorted(nid for nid in referenced if nid in node_snap_edges)
    if not dangling:
        return 0

    # nodes that are still part of the current graph need no reconnection
    current_node_ids: set[NodeId_int] = set()
    for eid in curr_edge_ids:
        current_node_ids.update(edges_by_id[eid]["node_ids"])

    def edge_line(eid: EdgeId_int) -> LineString:
        a, b = edges_by_id[eid]["node_ids"]
        return LineString([nodes_by_id[a]["coord"], nodes_by_id[b]["coord"]])

    def connector_is_clear(p0: Point, p1: Point) -> bool:
        if p0.distance(p1) < on_edge_distance:
            return True
        connector = LineString([p0, p1])
        return len(building_spatial_index.query(connector, predicate="intersects")) == 0

    def fallback_candidates(point: Point) -> set[EdgeId_int]:
        edge_id_list = list(curr_edge_ids)
        tree = shapely.STRtree([edge_line(eid) for eid in edge_id_list])
        hits = tree.query_nearest(point, max_distance=fallback_radius)
        return {edge_id_list[i] for i in hits}

    reconnected = 0

    for nid in dangling:
        snap_edges = node_snap_edges.pop(nid)
        if nid in current_node_ids:
            continue

        node_point = Point(nodes_by_id[nid]["coord"])

        # ---- candidates: replaced surroundings, resolved to what currently exists
        candidates = resolve_edge_ids(snap_edges, curr_edge_ids, edge_replacements)
        if not candidates:
            candidates = fallback_candidates(node_point)
            print(
                f"{PRINT_WARN} warning: node {nid} has no surviving snap edges, fallback found {len(candidates)} {PRINT_RESET}")
            if not candidates:
                continue

        # ---- choose the closest candidate with a building-free connector
        ranked = sorted(
            ((edge_line(eid), eid) for eid in candidates),
            key=lambda item: item[0].distance(node_point),
        )
        chosen_line, chosen_eid = ranked[0]
        for line, eid in ranked:
            if connector_is_clear(node_point, line.interpolate(line.project(node_point))):
                chosen_line, chosen_eid = line, eid
                break
        else:
            print(
                f"{PRINT_WARN} warning: every connector of node {nid} intersects a building, using closest edge {PRINT_RESET}")

        # ---- target node: existing endpoint, the node itself, or a new split node
        a, b = edges_by_id[chosen_eid]["node_ids"]
        projected = chosen_line.interpolate(chosen_line.project(node_point))

        if projected.distance(Point(nodes_by_id[a]["coord"])) < vertex_snap_distance:
            target = a
        elif projected.distance(Point(nodes_by_id[b]["coord"])) < vertex_snap_distance:
            target = b
        else:
            if node_point.distance(projected) < on_edge_distance:
                target = nid  # node already lies on the edge, insert it directly
            else:
                target = ids.node()
                nodes_by_id[target] = StreetNode(
                    node_id=target,
                    coord=(projected.x, projected.y),
                    degree=3,
                )
            split_edge_at_nodes(chosen_eid, [target], edges_by_id, node_pair_to_street_edge,
                                curr_edge_ids, ids, edge_replacements, synthetic_edge_ids)

        # ---- connector of the new street type
        if target != nid:
            node_pair_ids = get_sorted_node_pair_ids((nid, target))
            existing = node_pair_to_street_edge.get(node_pair_ids)
            if existing is None or (existing not in curr_edge_ids and existing not in new_edge_ids):
                connector_id = ids.edge()
                edges_by_id[connector_id] = StreetEdge(
                    edge_id=connector_id,
                    node_ids=node_pair_ids,
                    type=street_type,
                )
                node_pair_to_street_edge[node_pair_ids] = connector_id
                new_edge_ids.add(connector_id)
                synthetic_edge_ids.add(connector_id)

        reconnected += 1

    return reconnected


def filter_building_hugging_edges(
        street_type: str,
        new_edge_ids: set[EdgeId_int],
        nodes_by_id: dict[NodeId_int, StreetNode],
        edges_by_id: dict[EdgeId_int, StreetEdge],
        curr_edge_ids: set[EdgeId_int],
        building_spatial_index: SpatialIndex,
        building_geometries,
        config: dict[str, dict[str, float]] = BUILDING_HUG_FILTER,
) -> set[EdgeId_int]:
    """
    Drop chains of new edges that run along building walls for most of their length.
    Chains go between junctions, dead ends and nodes touching the existing network.
    new_edge_ids is modified in place, the removed edge ids are returned.
    """
    params = config.get(street_type)
    if params is None or not new_edge_ids:
        return set()
    distance = params["distance"]
    max_fraction = params["max_fraction"]
    min_length = params["min_length"]

    # ---- chains of new edges
    adjacency: dict[NodeId_int, list[EdgeId_int]] = defaultdict(list)
    for eid in new_edge_ids:
        a, b = edges_by_id[eid]["node_ids"]
        adjacency[a].append(eid)
        adjacency[b].append(eid)

    current_nodes: set[NodeId_int] = set()
    for eid in curr_edge_ids:
        current_nodes.update(edges_by_id[eid]["node_ids"])

    break_nodes = {n for n, eids in adjacency.items() if len(eids) != 2 or n in current_nodes}
    visited: set[EdgeId_int] = set()

    def walk(start: NodeId_int, first_eid: EdgeId_int) -> list[EdgeId_int]:
        chain: list[EdgeId_int] = []
        node, eid = start, first_eid
        while True:
            chain.append(eid)
            visited.add(eid)
            a, b = edges_by_id[eid]["node_ids"]
            node = b if node == a else a
            if node in break_nodes or node == start:
                break
            eid = next((e for e in adjacency[node] if e not in visited), None)
            if eid is None:
                break
        return chain

    chains: list[set[EdgeId_int]] = []
    for start in break_nodes:
        for eid in adjacency[start]:
            if eid not in visited:
                chains.append(walk(start, eid))
    for eid in new_edge_ids:  # closed loops without any break node
        if eid not in visited:
            chains.append(walk(edges_by_id[eid]["node_ids"][0], eid))

    # ---- measure how much of each chain runs along building walls
    removed: set[EdgeId_int] = set()
    for chain in chains:
        lines = [
            LineString([nodes_by_id[a]["coord"], nodes_by_id[b]["coord"]])
            for a, b in (edges_by_id[eid]["node_ids"] for eid in chain)
        ]

        chain_geom = shapely.MultiLineString(lines)
        hits = building_spatial_index.query(chain_geom.buffer(distance), predicate="intersects")
        if len(hits) == 0:
            continue
        near_walls = unary_union([building_geometries[h].boundary for h in hits]).buffer(distance)

        # per edge: does it run along a wall?
        hugging = [
            line.length > 0 and line.intersection(near_walls).length / line.length >= max_fraction
            for line in lines
        ]

        # consecutive hugging edges form a run, long runs are dropped
        run_edges: list[EdgeId_int] = []
        run_length = 0.0
        for eid, line, is_hugging in [*zip(chain, lines, hugging), (None, None, False)]:
            if is_hugging:
                run_edges.append(eid)
                run_length += line.length
                continue
            if run_edges and run_length >= min_length:
                removed.update(run_edges)
            run_edges, run_length = [], 0.0

    new_edge_ids -= removed
    return removed


def split_edge_at_nodes(
        eid: EdgeId_int,
        split_node_ids: list[NodeId_int],  # ordered from node_ids[0] towards node_ids[1]
        edges_by_id: dict[EdgeId_int, StreetEdge],
        node_pair_to_street_edge: dict[NodePairIds, EdgeId_int],
        curr_edge_ids: set[EdgeId_int],
        ids: IdAllocator,
        edge_replacements: dict[EdgeId_int, set[EdgeId_int]],
        synthetic_edge_ids: set[EdgeId_int],
        new_edge_ids: set[EdgeId_int] | None = None,
) -> set[EdgeId_int]:
    a, b = edges_by_id[eid]["node_ids"]
    edge_type = edges_by_id[eid]["type"]
    node_pair_to_street_edge.pop(get_sorted_node_pair_ids((a, b)), None)

    chain = [a, *split_node_ids, b]
    children: set[EdgeId_int] = set()
    for u, v in zip(chain[:-1], chain[1:]):
        child = ids.edge()
        node_pair_ids = get_sorted_node_pair_ids((u, v))
        edges_by_id[child] = StreetEdge(edge_id=child, node_ids=node_pair_ids, type=edge_type)
        node_pair_to_street_edge[node_pair_ids] = child
        children.add(child)

    curr_edge_ids.discard(eid)
    curr_edge_ids.update(children)
    edge_replacements[eid] = children

    if eid in synthetic_edge_ids:
        synthetic_edge_ids.update(children)
    if new_edge_ids is not None and eid in new_edge_ids:
        new_edge_ids.discard(eid)
        new_edge_ids.update(children)

    return children


def insert_crossing_nodes(
        check_edge_ids: set[EdgeId_int],
        new_edge_ids: set[EdgeId_int],
        nodes_by_id: dict[NodeId_int, StreetNode],
        edges_by_id: dict[EdgeId_int, StreetEdge],
        node_pair_to_street_edge: dict[NodePairIds, EdgeId_int],
        curr_edge_ids: set[EdgeId_int],
        ids: IdAllocator,
        edge_replacements: dict[EdgeId_int, set[EdgeId_int]],
        synthetic_edge_ids: set[EdgeId_int],
        eps: float = 1e-6,
) -> int:
    """
    Insert shared nodes where edges in check_edge_ids cross current edges without a node.
    Only crossings involving at least one synthetic edge (geometry created by us) are mended,
    crossings between two OSM edges stay untouched (bridges / tunnels).
    Returns the number of mended crossings.
    """
    edge_id_list = list(curr_edge_ids)
    index_of = {eid: i for i, eid in enumerate(edge_id_list)}
    lines = [
        LineString([nodes_by_id[a]["coord"], nodes_by_id[b]["coord"]])
        for a, b in (edges_by_id[eid]["node_ids"] for eid in edge_id_list)
    ]
    tree = shapely.STRtree(lines)

    check_list = [eid for eid in check_edge_ids if eid in index_of]
    if not check_list:
        return 0
    left, right = tree.query([lines[index_of[eid]] for eid in check_list], predicate="intersects")

    split_positions: dict[EdgeId_int, dict[NodeId_int, float]] = defaultdict(dict)
    point_nodes: dict[tuple[float, float], NodeId_int] = {}
    seen_pairs: set[frozenset[EdgeId_int]] = set()
    mended = 0

    for li, ri in zip(left, right):
        e1, e2 = check_list[li], edge_id_list[ri]
        pair = frozenset((e1, e2))
        if e1 == e2 or pair in seen_pairs:
            continue
        seen_pairs.add(pair)

        if e1 not in synthetic_edge_ids and e2 not in synthetic_edge_ids:
            continue  # osm vs osm: possibly a bridge, leave it

        nodes1 = set(edges_by_id[e1]["node_ids"])
        nodes2 = set(edges_by_id[e2]["node_ids"])
        if nodes1 & nodes2:
            continue  # already connected

        line1, line2 = lines[index_of[e1]], lines[index_of[e2]]
        inter = line1.intersection(line2)
        if inter.geom_type != "Point":
            print(
                f"{PRINT_WARN} warning: edges {e1} and {e2} overlap ({inter.geom_type}), cannot insert crossing {PRINT_RESET}")
            continue
        p = Point(inter.x, inter.y)

        # reuse an endpoint if the crossing sits on one (T-touch), else one shared node per location
        node_id = next(
            (nid for nid in nodes1 | nodes2 if Point(nodes_by_id[nid]["coord"]).distance(p) < eps),
            None,
        )
        if node_id is None:
            key = (round(p.x, 6), round(p.y, 6))
            node_id = point_nodes.get(key)
            if node_id is None:
                node_id = ids.node()
                nodes_by_id[node_id] = StreetNode(node_id=node_id, coord=(p.x, p.y), degree=4)
                point_nodes[key] = node_id

        for eid, nodes, line in ((e1, nodes1, line1), (e2, nodes2, line2)):
            if node_id in nodes:
                continue
            position = line.project(p)
            if position < eps or position > line.length - eps:
                print(
                    f"{PRINT_WARN} warning: crossing of {e1}/{e2} hits an endpoint of {eid} with a different node id {PRINT_RESET}")
                continue
            split_positions[eid][node_id] = position

        mended += 1

    for eid, positions in split_positions.items():
        ordered = [nid for nid, _ in sorted(positions.items(), key=lambda item: item[1])]
        split_edge_at_nodes(
            eid, ordered, edges_by_id, node_pair_to_street_edge, curr_edge_ids, ids,
            edge_replacements, synthetic_edge_ids, new_edge_ids,
        )

    return mended


def get_node_to_edge_map(
        edge_ids: set[EdgeId_int],
        nodes_by_id: dict[NodeId_int, StreetNode],
        edges_by_id: dict[EdgeId_int, StreetEdge]
) -> tuple[
    dict[NodeId_int, list[EdgeId_int]],
    set[NodeId_int],
    set[NodeId_int]
]:
    new_map: dict[NodeId_int, list[EdgeId_int]] = defaultdict(list)

    for edge_id in edge_ids:

        # get current nodes
        curr_street = edges_by_id[edge_id]
        for node_id in curr_street["node_ids"]:
            new_map[node_id].append(edge_id)

            # update / reset junction property
            new_degree: int = len(new_map[node_id])
            nodes_by_id[node_id]["degree"] = new_degree

    dead_ends: set[NodeId_int] = set()
    junctions: set[NodeId_int] = set()

    for node in nodes_by_id.values():
        if node["degree"] == 1:
            dead_ends.add(node["node_id"])
        elif node["degree"] >= 3:
            junctions.add(node["node_id"])

    # print(dead_ends)
    return new_map, dead_ends, junctions


def build_segment_graph(
        node_to_edge_map: dict[NodeId_int, list[EdgeId_int]],
        significant_nodes: set[NodeId_int],
        edges_by_id: dict[EdgeId_int, OSMEdge],
        new_edge_ids: set[EdgeId_int]
) -> tuple[dict[EdgeId_int, SegmentEdge], dict[NodeId_int, list[EdgeId_int]]]:
    segment_edges: dict[EdgeId_int, SegmentEdge] = {}
    node_to_segment_edges: dict[NodeId_int, list[EdgeId_int]] = defaultdict(list)
    visited_edges: set[EdgeId_int] = set()
    next_segment_id = 0

    for start_node in significant_nodes:
        for edge_id in node_to_edge_map[start_node]:
            if edge_id in visited_edges:
                continue

            # walk the chain until we hit another significant node
            original_edge_ids: list[EdgeId_int] = []
            curr_node = start_node
            curr_edge_id = edge_id

            while True:
                original_edge_ids.append(curr_edge_id)
                visited_edges.add(curr_edge_id)

                # get the other end of this edge
                node_a, node_b = edges_by_id[curr_edge_id]["node_ids"]
                next_node = node_b if node_a == curr_node else node_a

                if next_node in significant_nodes:
                    # reached the other significant node, done
                    new_edge_id = EdgeId_int(next_segment_id)
                    segment_edges[new_edge_id] = SegmentEdge(
                        segment_edge_id=new_edge_id,
                        node_ids=(start_node, next_node),
                        edge_ids=original_edge_ids,
                        is_new=len(set(original_edge_ids).intersection(new_edge_ids)) > 0
                    )
                    node_to_segment_edges[start_node].append(new_edge_id)
                    node_to_segment_edges[next_node].append(new_edge_id)
                    next_segment_id += 1
                    break

                # degree-2 node, continue walking: find the edge that isn't the one we came from
                next_edge_id = next(e for e in node_to_edge_map[next_node] if e != curr_edge_id)
                curr_node = next_node
                curr_edge_id = next_edge_id

    return segment_edges, node_to_segment_edges


def bfs_shortest_path(
        start: NodeId_int,
        end: NodeId_int,
        ignored_edge_id: EdgeId_int,
        node_to_abstract_edges: dict[NodeId_int, list[EdgeId_int]],
        abstract_edges: dict[EdgeId_int, SegmentEdge],
) -> list[EdgeId_int] | None:
    queue = deque([(start, [])])
    visited = {start}

    while queue:
        current_node, path = queue.popleft()

        for edge_id in node_to_abstract_edges[current_node]:
            if edge_id == ignored_edge_id:
                continue

            edge = abstract_edges[edge_id]
            u, v = edge["node_ids"]
            neighbor = v if current_node == u else u
            new_path = path + [edge_id]

            if neighbor == end:
                return new_path

            if neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, new_path))

    return None


def dijkstra_paths_from_root(
        root: int,
        targets: list[int],
        node_coords: np.ndarray,
        edges: list[tuple[int, int]],
) -> dict[int, list[int] | None]:
    """Shortest paths by length (meters) from root to each target, as lists of edge indices."""
    node_to_edges: dict[int, list[int]] = defaultdict(list)
    for i, (a, b) in enumerate(edges):
        node_to_edges[a].append(i)
        node_to_edges[b].append(i)

    edge_lengths = [float(np.linalg.norm(node_coords[a] - node_coords[b])) for a, b in edges]

    dist: dict[int, float] = {root: 0.0}
    pred_edge: dict[int, int] = {}
    heap: list[tuple[float, int]] = [(0.0, root)]
    remaining = set(targets)

    while heap and remaining:
        d, node = heapq.heappop(heap)
        if d > dist[node]:
            continue  # outdated heap entry
        remaining.discard(node)

        for edge_id in node_to_edges[node]:
            a, b = edges[edge_id]
            neighbor = b if node == a else a
            nd = d + edge_lengths[edge_id]
            if nd < dist.get(neighbor, float("inf")):
                dist[neighbor] = nd
                pred_edge[neighbor] = edge_id
                heapq.heappush(heap, (nd, neighbor))

    paths: dict[int, list[int] | None] = {}
    for target in targets:
        if target not in dist:
            paths[target] = None
            continue
        path: list[int] = []
        node = target
        while node != root:
            edge_id = pred_edge[node]
            path.append(edge_id)
            a, b = edges[edge_id]
            node = a if node == b else b
        paths[target] = path[::-1]

    return paths
