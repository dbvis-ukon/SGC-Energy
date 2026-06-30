from app.processing.data_parsing.grid.grid_geometry_matching_helper import match_path_segment, verify_graph_integrity
from app.processing.data_parsing.grid.grid_types.graph_types import (GridEdge, NodePairToEdgeMapType, PathSegment,
                                                                     CoordToNodeMap, NodeId_int, GridNode)


def create_fully_connected_graph(all_points: dict[NodeId_int, GridNode],
                                 coord_to_node_id: CoordToNodeMap,
                                 provider_ids: set[int],
                                 consumer_ids: set[int],
                                 all_path_segments: tuple[list[PathSegment], list[PathSegment], list[PathSegment]],
                                 all_edges: list[GridEdge],
                                 node_pair_to_edge_map: NodePairToEdgeMapType,
                                 node_connection_key: str,
                                 node_junction_key: str,
                                 node_end_key: str):
    # split into semantic segments
    fully, stubs, free = all_path_segments

    # matching pass to have a proper graph structure with edges spanning between nodes with coordinates
    all_points = match_path_segment(all_points,
                                    coord_to_node_id,
                                    fully,
                                    stubs,
                                    free,
                                    all_edges,
                                    node_pair_to_edge_map,
                                    node_junction_key)
    # returns just new points, edges are added in place into 'all_edges'

    # verify integrity and correct the node types
    verify_graph_integrity(all_points,
                           all_edges,
                           provider_ids,
                           consumer_ids,
                           node_connection_key,
                           node_junction_key,
                           node_end_key)

    return all_points, all_edges
