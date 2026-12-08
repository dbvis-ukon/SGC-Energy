import math
from collections import defaultdict

from app.data_models.base_data_types import NodeId_int, CoordToNodeMap, NodePairToEdgeMapType, EdgeId_int, NodePairIds, \
    Coord2D, NodeAdjacencyMap
from app.processing.data_parsing.grid.grid_geometry_categorization_helper import add_new_edge, add_new_node, \
    get_node_pair
from app.processing.data_parsing.grid.grid_types.custom_STRtree import build_endpoint_index, Endpoint
from app.processing.data_parsing.grid.grid_types.graph_types import GridNode, PathSegment, GridEdge, PathSegmentKind


def match_path_segment(all_points: dict[NodeId_int, GridNode],
                       coord_to_node_id: CoordToNodeMap,
                       fully: list[PathSegment],
                       stubs: list[PathSegment],
                       free: list[PathSegment],
                       all_edges: list[GridEdge],
                       node_pair_to_edge_map: NodePairToEdgeMapType,
                       node_junction_key: str) -> dict[NodeId_int, GridNode]:
    endpoint_index = build_endpoint_index(stubs, free, all_points)

    all_path_parts = fully + stubs + free
    already_matched_node_ids: set[NodeId_int] = set()
    curr_node_num: int = len(all_points)

    for path_seg_part in all_path_parts:

        curr_node_id_list: list[NodeId_int] = [NodeId_int(x) for x in path_seg_part["node_id_list"]]
        curr_part_id = path_seg_part["part_id"]

        for start_id, end_id in zip(curr_node_id_list, curr_node_id_list[1:]):

            hits = endpoint_index.edge_corridor_hits_by_coords(
                start_id,
                end_id,
                all_points,
                eps=0.08,
                exclude_node_ids=already_matched_node_ids,
                exclude_parent_part_ids={curr_part_id},  # optional: avoid self-part matches
                only_available=True,
                snap_guard=0.1
            )

            if len(hits) > 0:

                # since the hits are sorted, we always go from closest to start to closest to end.
                # thus, if we need to add a new node in between, we can just update the segment between this and end_id
                prev_node_id = start_id

                for hit in hits:
                    # print(hit)
                    curr_endpoint: Endpoint = endpoint_index.endpoints[hit.endpoint_idx]
                    # print(curr_endpoint)

                    # keep track so we don't match endpoints multiple times
                    already_matched_node_ids.add(curr_endpoint.node_id)

                    curr_path_segment_part = free[
                        curr_endpoint.parent_part_id] if curr_endpoint.kind == PathSegmentKind.FREE else stubs[
                        curr_endpoint.parent_part_id]

                    # Base case, we already know the node so we just add an edge
                    if hit.attach_node_id is not None:
                        add_new_edge(hit.attach_node_id,
                                     curr_endpoint.node_id,
                                     all_edges,
                                     node_pair_to_edge_map,
                                     curr_path_segment_part["sub_net_id"],
                                     curr_path_segment_part["cable_type"])

                    else:
                        new_coord = hit.attach_xy
                        # now it gets funny, since we need to add a new node and replace the existing edge
                        new_node_id = add_new_node(new_coord,
                                                   all_points,
                                                   curr_node_num,
                                                   curr_path_segment_part["sub_net_id"],
                                                   node_junction_key,
                                                   coord_to_node_id)
                        # all_points[NodeId_int(new_node_id)]["coord"] = new_coord

                        if new_node_id != prev_node_id:  # we might already add it before from another match

                            # then split the existing edge and rewire to the now three nodes
                            curr_node_pair = get_node_pair(prev_node_id, end_id)
                            edge_id_to_update: EdgeId_int = node_pair_to_edge_map[curr_node_pair]
                            edge_to_update = all_edges[int(edge_id_to_update)]
                            new_node_pair: NodePairIds = get_node_pair(prev_node_id, new_node_id)

                            # manipulate the existing edge, very carefully
                            edge_to_update["node_ids"] = new_node_pair  # update the node_ids in the edge
                            node_pair_to_edge_map.pop(curr_node_pair)  # remove old mapping
                            node_pair_to_edge_map[new_node_pair] = edge_id_to_update  # add new mapping

                            # now add the new edge to keep the old connection working through our new node
                            add_new_edge(new_node_id,
                                         end_id,
                                         all_edges,
                                         node_pair_to_edge_map,
                                         edge_to_update["sub_net_id"],  # take the existing attributes
                                         edge_to_update["cable_type"])  # ^^

                        # now connect the matched endpoint
                        add_new_edge(new_node_id,
                                     curr_endpoint.node_id,
                                     all_edges,
                                     node_pair_to_edge_map,
                                     curr_path_segment_part["sub_net_id"],
                                     curr_path_segment_part["cable_type"])

                        # if we need to add another node, we now do it by splitting the edge between new_node_id and end_id
                        prev_node_id = new_node_id
                    # print("\n\n")

    return all_points


def euclidean_distance(a: Coord2D, b: Coord2D) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def reachability_check(node_set: set[NodeId_int], all_edges: list[GridEdge], adj: NodeAdjacencyMap):
    # Start from the first edge's first endpoint
    start = all_edges[0]["node_ids"][0]

    # BFS/DFS
    seen: set[NodeId_int] = {start}
    stack = [start]
    while stack:
        v = stack.pop()
        for nb in adj[v]:
            if nb not in seen:
                seen.add(nb)
                stack.append(nb)

    unreachable = node_set - seen
    edges_outside = [e for e in all_edges
                     if e["node_ids"][0] in unreachable or e["node_ids"][1] in unreachable]
    return seen, list(unreachable), list(edges_outside)


def verify_graph_integrity(all_points: dict[NodeId_int, GridNode],
                           all_edges: list[GridEdge],
                           provider_ids: set[int],
                           consumer_ids: set[int],
                           node_connection_key: str,
                           node_junction_key: str,
                           node_end_key: str):
    # Build adjacency list: node_id -> set(neighbors)
    adj: NodeAdjacencyMap = defaultdict(set)
    node_set: set[NodeId_int] = set()

    for row in all_edges:
        a, b = row["node_ids"]
        adj[a].add(b)
        adj[b].add(a)
        node_set.add(a)
        node_set.add(b)
        row["length"] = round(euclidean_distance(all_points[a]["coord"], all_points[b]["coord"]), 3)

    # check if the graph is one full component
    reached, unreachable_nodes, unreachable_edges = reachability_check(node_set, all_edges, adj)

    # assertions for graph structure
    assert not unreachable_nodes, (
        f"Graph is disconnected. Unreachable nodes: {unreachable_nodes} | "
        f"Edges outside main component: {len(unreachable_edges)}"
    )

    # check against the number of nodes in gdf
    all_node_ids = set(all_points.keys())
    assert reached == all_node_ids, (
        f"Mismatch between reachable nodes ({len(reached)}) and GeoDataFrame nodes "
        f"({len(all_node_ids)}). Diff: {all_node_ids - reached}"
    )

    # create a full set of landmarks, '|' is the union operator for sets, like '+' would be for lists to concat
    known_landmarks = provider_ids | consumer_ids

    for node in all_points.values():
        curr_id = node["node_id"]

        if curr_id not in known_landmarks:
            curr_degree = len(adj[curr_id])

            if curr_degree < 1:
                node["type"] = node_end_key
            elif curr_degree == 1:
                node["type"] = node_end_key
            elif curr_degree == 2:
                node["type"] = node_connection_key
            else:
                node["type"] = node_junction_key

        # else: leave original node types alone and don't accidentally overwrite them
