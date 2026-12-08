from typing import Any, Optional

import geopandas as gpd
from shapely import LineString, Point

from app.data_models.base_data_types import Coord2D, NodeId_int, NodePairIds, NodePairToEdgeMapType, EdgeId_int, \
    CoordToNodeMap
from app.processing.data_parsing.grid.grid_types.graph_types import GridNode, GridEdge, PathSegmentKind, PathSegment


# Helpers
def to_int(x: Optional[Any]) -> Optional[int]:
    return None if x is None else int(x)


def to_float(x: Optional[Any]) -> Optional[float]:
    return None if x is None else float(x)


def to_bool(x: Optional[Any]) -> Optional[bool]:
    return None if x is None else bool(x)


def round_coords(geom, precision: int = 2):
    if geom is None:
        return None

    if isinstance(geom, tuple) and len(geom) == 2 and all(isinstance(c, (int, float)) for c in geom):
        return round(geom[0], precision), round(geom[1], precision)
    elif isinstance(geom, Point):
        return Point(round(geom.x, precision), round(geom.y, precision))
    elif isinstance(geom, LineString):
        return LineString([(round(x, precision), round(y, precision)) for x, y in geom.coords])
    else:
        # no support for Polygon, MultiPoint, MultiLineString, etc. as they are not part of the power graph
        return geom


def round_geometry(gdf: gpd.GeoDataFrame, precision: int = 2) -> gpd.GeoDataFrame:
    rounded_geom = gdf.geometry.apply(lambda geom: round_coords(geom, precision))
    return gdf.assign(geometry=rounded_geom)


def snap_coord(coord: Coord2D, tol: float = 0.05) -> tuple[float, float]:
    """Snap coordinate to nearest grid point defined by tol (in meters)."""
    x = round(round(coord[0] / tol) * tol, 2)
    y = round(round(coord[1] / tol) * tol, 2)
    return x, y


def add_new_node(
        curr_coord: Coord2D,
        new_nodes: dict[NodeId_int, GridNode],
        curr_node_num: int,
        curr_sub_net: int,
        sub_node_key: str,
        coord_to_node_id: dict[tuple[float, float], NodeId_int],
        node_name: str = "-",
        known_landmarks: Optional[set[int]] = None,
        contained_landmarks: Optional[set[int]] = None,
        tol: float = 0.05,
) -> NodeId_int:
    snapped = snap_coord(curr_coord, tol)
    existing_node_id = coord_to_node_id.get(snapped)

    if existing_node_id is not None:
        curr_node_id = existing_node_id
        if known_landmarks is not None and curr_node_id in known_landmarks:
            contained_landmarks.add(curr_node_id)
    else:
        curr_node_id: NodeId_int = NodeId_int(curr_node_num + len(new_nodes))
        new_node: GridNode = {
            "sub_net_id": curr_sub_net,
            "node_id": curr_node_id,
            "name": node_name,
            "type": sub_node_key,
            "coord": snapped,  # store snapped coord directly
        }

        new_nodes[curr_node_id] = new_node
        coord_to_node_id[snapped] = curr_node_id

    return curr_node_id


def get_node_pair(id1: int, id2: int) -> NodePairIds:
    [n1, n2] = sorted([id1, id2])  # always have the smaller id first so we can check for duplicates
    return NodeId_int(n1), NodeId_int(n2)


def add_new_edge(id1: int,
                 id2: int,
                 all_edges: list[GridEdge],
                 nodes_to_edge_map: NodePairToEdgeMapType,
                 curr_sub_net: int,
                 curr_cable_type: int
                 ):
    if id1 == id2:
        return
    node_pair: NodePairIds = get_node_pair(id1, id2)

    existing_edge_id: EdgeId_int = nodes_to_edge_map.get(node_pair)

    if existing_edge_id is not None:
        all_edges[existing_edge_id]["occurrence"] += 1

    else:
        new_edge_id = EdgeId_int(len(all_edges))
        all_edges.append({
            "sub_net_id": curr_sub_net,
            "edge_id": new_edge_id,
            "cable_type": curr_cable_type,
            "node_ids": node_pair,
            "occurrence": 1,
            "length": 0.0  # keep 0 for now, we fill it later!
        })

        nodes_to_edge_map[node_pair] = new_edge_id


# helper function for adding potentially duplicate node_ids in the curr_sub_segment_id_list
def add_to_unique_id_list(id_list: list[int], new_id: int) -> bool:
    if new_id not in id_list:
        id_list.append(new_id)
        return True
    return False


# categorization
def categorize_points(
        points_gdf: gpd.GeoDataFrame,
        lv_transformer_key: str,
        lv_distribution_key: str,
        lv_consumer_key: str
) -> tuple[dict[NodeId_int, GridNode], set[int], set[int], CoordToNodeMap]:
    # remove excess precision
    rounded_points = round_geometry(points_gdf)

    curr_node_num = 0
    new_nodes: dict[NodeId_int, GridNode] = dict()
    coord_to_node_id: CoordToNodeMap = {}

    provider_ids: set[NodeId_int] = set()
    consumer_ids: set[NodeId_int] = set()

    for idx, node in rounded_points.iterrows():

        curr_node_type = node["sType"]
        node_id = add_new_node((node.geometry.x, node.geometry.y),
                               new_nodes,
                               curr_node_num,
                               node["sub_net_id"],
                               curr_node_type,
                               coord_to_node_id,
                               node_name=node["loc_name"] or "-"
                               )

        if curr_node_type == lv_transformer_key or curr_node_type == lv_distribution_key:
            provider_ids.add(node_id)
        elif curr_node_type == lv_consumer_key:
            consumer_ids.add(node_id)

    assert len(provider_ids) + len(consumer_ids) == len(new_nodes.keys())

    return new_nodes, provider_ids, consumer_ids, coord_to_node_id


def create_path_segment(
        new_id: int,
        curr_path_ids: list[int],
        curr_sub_net_id: int,
        curr_cable_type: int,
        kind: PathSegmentKind,
        start_is_landmark: bool,
        end_is_landmark: bool) -> PathSegment:
    return {
        'sub_net_id': curr_sub_net_id,
        'part_id': new_id,
        'cable_type': curr_cable_type,
        'node_id_list': curr_path_ids,
        'kind': kind,
        'start_is_landmark': start_is_landmark,
        'end_is_landmark': end_is_landmark
    }


def categorize_path_segment(
        node_ids: list[int],
        fully: list[PathSegment],
        stubs: list[PathSegment],
        free: list[PathSegment],
        curr_landmarks: list[int],
        curr_sub_net_id,
        curr_cable_type) -> tuple[
    list[PathSegment], list[PathSegment], list[PathSegment]]:
    if len(node_ids) < 2:
        print("invalid segment")
        print(node_ids)

    else:

        # indices where a landmark occurs in this path
        landmark_indices = [i for i, n_id in enumerate(node_ids) if n_id in curr_landmarks]

        if not landmark_indices:
            # the whole thing is FREE
            free.append(create_path_segment(len(free),
                                            node_ids,
                                            curr_sub_net_id,
                                            curr_cable_type,
                                            PathSegmentKind.FREE,
                                            False,
                                            False)
                        )

            # Fallthrough skip since we already added all node_ids from this segment
        else:
            # leading stub (if first landmark not at index 0)
            first_lm = landmark_indices[0]
            if first_lm > 0:
                part = node_ids[:first_lm + 1]  # ... -> landmark
                part = list(reversed(part))  # orient so landmark is first
                stubs.append(create_path_segment(
                    len(stubs),
                    part,
                    curr_sub_net_id,
                    curr_cable_type,
                    PathSegmentKind.STUB,
                    True,
                    False)
                )

            # fully connected spans between consecutive landmarks
            for a, b in zip(landmark_indices, landmark_indices[1:]):
                if b > a:
                    part = node_ids[a:b + 1]  # landmark ... landmark
                    fully.append(create_path_segment(
                        len(fully),
                        part,
                        curr_sub_net_id,
                        curr_cable_type,
                        PathSegmentKind.FULL,
                        True,
                        True)
                    )

            # trailing stub (if last landmark not at the end)
            last_lm = landmark_indices[-1]
            if last_lm < len(node_ids) - 1:
                part = node_ids[last_lm:]  # landmark -> ...
                stubs.append(create_path_segment(
                    len(stubs),
                    part,
                    curr_sub_net_id,
                    curr_cable_type,
                    PathSegmentKind.STUB,
                    True,
                    False)
                )

    return fully, stubs, free


def categorize_lines(lines_gdf: gpd.GeoDataFrame,
                     provider_ids: set[int],
                     consumer_ids: set[int],
                     sub_node_key: str,
                     cable_translation_map: dict[str, int],
                     all_points: dict[NodeId_int, GridNode],
                     coord_to_node_id: CoordToNodeMap
                     ) -> tuple[
    dict[NodeId_int, GridNode],
    tuple[list[PathSegment], list[PathSegment], list[PathSegment]],
    list[GridEdge],
    NodePairToEdgeMapType
]:
    # create a full set of landmarks, '|' is the union operator for sets, like '+' would be for lists to concat
    known_landmarks = provider_ids | consumer_ids

    # round all coords inside the provided linestring to remove excess precision
    lines_gdf = round_geometry(lines_gdf)
    curr_node_num: int = len(all_points)

    fully: list[PathSegment] = []
    stubs: list[PathSegment] = []
    free: list[PathSegment] = []
    new_edges: list[GridEdge] = []
    node_ids_edge_map: NodePairToEdgeMapType = {}

    for _, row in lines_gdf.iterrows():
        curr_geom = row["geometry"]
        curr_sub_net = row["sub_net_id"]
        curr_cable_type = cable_translation_map[str(curr_sub_net) + '#' + row["typ_id"]]

        # go over all coords in the linestring
        curr_path_node_ids: list[int] = []

        contained_landmarks: set[int] = set()

        for path_sub_segment_idx in range(0, len(curr_geom.coords)):

            # add a new node for every coord in the linestring, it the coord isn't already known
            curr_coord: Coord2D = (curr_geom.coords[path_sub_segment_idx][0], curr_geom.coords[path_sub_segment_idx][1])

            curr_node_id = add_new_node(curr_coord,
                                        all_points,
                                        curr_node_num,
                                        curr_sub_net,
                                        sub_node_key,
                                        coord_to_node_id,
                                        known_landmarks=known_landmarks,
                                        contained_landmarks=contained_landmarks)

            # append id for this sub_segment so the parent segment knows its children
            was_added = add_to_unique_id_list(curr_path_node_ids, curr_node_id)

            # check for duplicates early and only proceed when we have a new node
            if was_added and path_sub_segment_idx > 0:
                # Starting with the second node, we add sub_segment_edges between current and previous.
                # Won't fail with the sub_segment_id as the first can never be a duplicate

                # since we might skip ids because of the de-duplication, we need to find the last two nodes like this:
                curr_index = len(curr_path_node_ids) - 1

                node_id1: int = curr_path_node_ids[curr_index]
                node_id2: int = curr_path_node_ids[curr_index - 1]

                add_new_edge(node_id1, node_id2, new_edges, node_ids_edge_map, curr_sub_net, curr_cable_type)

        # Now we store the whole path segment without any coords, but using our new node ids.
        fully, stubs, free = categorize_path_segment(curr_path_node_ids,
                                                     fully, stubs, free,
                                                     list(contained_landmarks), curr_sub_net, curr_cable_type)

    return all_points, tuple((fully, stubs, free)), new_edges, node_ids_edge_map
