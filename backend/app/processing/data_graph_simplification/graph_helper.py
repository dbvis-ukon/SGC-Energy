from collections import defaultdict, deque

from app.processing.data_graph_simplification.street_helper_types import StreetNode, StreetEdge, AbstractEdge
from app.processing.data_parsing.grid.grid_types.graph_types import NodeId_int, EdgeId_int
from app.processing.data_parsing.osm.osm_graph_types import OSMEdge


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


def build_abstract_graph(
        node_to_edge_map: dict[NodeId_int, list[EdgeId_int]],
        dead_ends: set[NodeId_int],
        junctions: set[NodeId_int],
        edges_by_id: dict[EdgeId_int, OSMEdge]
) -> tuple[dict[EdgeId_int, AbstractEdge], dict[NodeId_int, list[EdgeId_int]]]:
    significant_nodes = dead_ends | junctions
    abstract_edges: dict[EdgeId_int, AbstractEdge] = {}
    node_to_abstract_edges: dict[NodeId_int, list[EdgeId_int]] = defaultdict(list)
    visited_edges: set[EdgeId_int] = set()
    next_abstract_id = 0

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
                    new_edge_id = EdgeId_int(next_abstract_id)
                    abstract_edges[new_edge_id] = AbstractEdge(
                        abstract_edge_id=new_edge_id,
                        node_ids=(start_node, next_node),
                        original_edge_ids=original_edge_ids
                    )
                    node_to_abstract_edges[start_node].append(new_edge_id)
                    node_to_abstract_edges[next_node].append(new_edge_id)
                    next_abstract_id += 1
                    break

                # degree-2 node, continue walking: find the edge that isn't the one we came from
                next_edge_id = next(e for e in node_to_edge_map[next_node] if e != curr_edge_id)
                curr_node = next_node
                curr_edge_id = next_edge_id

    return abstract_edges, node_to_abstract_edges


def bfs_shortest_path(
        start: NodeId_int,
        end: NodeId_int,
        ignored_edge_id: EdgeId_int,
        node_to_abstract_edges: dict[NodeId_int, list[EdgeId_int]],
        abstract_edges: dict[EdgeId_int, AbstractEdge],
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


def order_cycle_nodes(
        start_node_id: NodeId_int,
        original_edge_ids: set[EdgeId_int],
        edges_by_id: dict[EdgeId_int, StreetEdge],
        node_to_original_edges: dict[NodeId_int, list[EdgeId_int]],  # your original graph index
) -> list[NodeId_int]:
    ordered_nodes = [start_node_id]
    visited_edges = set()
    current_node = start_node_id

    while True:
        # find an unvisited edge in our cycle
        next_edge_id = next(
            e for e in node_to_original_edges[current_node]
            if e in original_edge_ids and e not in visited_edges
        )

        visited_edges.add(next_edge_id)
        edge = edges_by_id[next_edge_id]
        u, v = edge["node_ids"]
        current_node = v if current_node == u else u

        if current_node == start_node_id:
            break

        ordered_nodes.append(current_node)

    return ordered_nodes  # pass directly to shapely Polygon(coords)
