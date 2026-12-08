from collections import defaultdict

import shapely
from shapely import LineString, Point

from app.data_models.base_data_types import NodeId_int, Coord2D, EdgeId_int
from app.processing.data_graph_simplification.simple_street_types import StreetNode, StreetEdge, HouseNode, IdAllocator
from app.processing.data_matching.cleaned_building_types import CleanPlotData, CleanBuildingData
from app.processing.data_parsing.grid.grid_types.custom_STRtree import quantize_to_regular_bins

STREET_TYPE_PENALTY: dict[str, float] = {
    'primary': 1.0,
    'secondary': 1.0,
    'tertiary': 1.0,
    'residential': 1.0,
    'living_street': 1.0,
    'pedestrian': 2.0,  # pedestrian zones often do carry addresses
    'service': 2.0,
    'cycleway': 3.0,
    'track': 3.0,
    'path': 4.0,
    'footway': 4.0,
    'unclassified': 4.0,
}


def centroid_coord(geometry) -> tuple[float, float]:
    c = geometry.centroid
    return c.x, c.y


def add_house_nodes(
        plots_data: list[CleanPlotData],
        buildings_by_id: dict[int, CleanBuildingData],
        nodes: list[StreetNode],
        ids: IdAllocator,
) -> tuple[list[NodeId_int], list[NodeId_int], dict[NodeId_int, list[NodeId_int]], dict[int, NodeId_int]]:
    new_house_node_ids: list[NodeId_int] = []
    new_side_node_ids: list[NodeId_int] = []
    house_to_side: dict[NodeId_int, list[NodeId_int]] = defaultdict(list)
    building_to_node: dict[int, NodeId_int] = {}

    # iterate over all plots and find main buildings with their auxiliaries
    for plot in plots_data:
        house_building_ids = plot["house_buildings"]

        curr_main_building_id = -1
        curr_max_base_area = -1

        for building_id in house_building_ids:
            curr_building = buildings_by_id[building_id]
            curr_base_area = curr_building["surfaces"]["base_area"]
            if curr_base_area > curr_max_base_area:
                curr_max_base_area = curr_base_area
                curr_main_building_id = curr_building["id"]

        if curr_main_building_id == -1:
            continue

        # main building point
        new_house_node = HouseNode(
            node_id=ids.node(),
            coord=centroid_coord(buildings_by_id[curr_main_building_id]["model"]["geometry"]),
            degree=-1,
            plot_id=plot["id"],
            is_main=True,
        )
        nodes.append(new_house_node)
        new_house_node_ids.append(new_house_node["node_id"])
        building_to_node[curr_main_building_id] = new_house_node["node_id"]

        # side buildings
        for b_id in house_building_ids:
            if b_id == curr_main_building_id:
                continue

            new_side_node = HouseNode(
                node_id=ids.node(),
                coord=centroid_coord(buildings_by_id[b_id]["model"]["geometry"]),
                degree=-1,
                plot_id=plot["id"],
                is_main=False,
            )
            nodes.append(new_side_node)
            new_side_node_ids.append(new_side_node["node_id"])
            building_to_node[b_id] = new_side_node["node_id"]
            house_to_side[new_house_node["node_id"]].append(new_side_node["node_id"])

    return new_house_node_ids, new_side_node_ids, house_to_side, building_to_node


def snap_point_to_line(pt: Point, line: LineString) -> float:
    s = line.project(pt)
    return s


def connect_houses(
        plots_data: list[CleanPlotData],
        building_data: list[CleanBuildingData],
        nodes: list[StreetNode],
        streets: list[StreetEdge],
        nodes_by_id: dict[int, StreetNode],
) -> tuple[dict[int, NodeId_int],]:
    buildings_by_id = {b["id"]: b for b in building_data}
    type_penalty: dict[str, float] = STREET_TYPE_PENALTY

    ids = IdAllocator(
        next_node_id=max(nodes_by_id, default=-1) + 1,
        next_edge_id=max((s["edge_id"] for s in streets), default=-1) + 1,
    )

    # ---- house nodes (added to nodes in place)
    house_node_ids, side_node_ids, house_to_side, building_to_node = add_house_nodes(
        plots_data, buildings_by_id, nodes, ids
    )

    # print(house_node_ids)
    # print(side_node_ids)
    # print(house_to_side)
    # print(building_to_node)

    for n in nodes:
        nodes_by_id.setdefault(n["node_id"], n)

    house_node_id_set = set(house_node_ids)
    house_nodes = [n for n in nodes if n["node_id"] in house_node_id_set]

    # ---- street geometry and index (only the streets that exist before connecting)
    streets_by_id: dict[EdgeId_int, StreetEdge] = {s["edge_id"]: s for s in streets}
    street_ids: list[EdgeId_int] = list(streets_by_id)
    street_lines: list[LineString] = [
        LineString([nodes_by_id[a]["coord"] for a in streets_by_id[eid]["node_ids"]])
        for eid in street_ids
    ]
    street_index_of = {eid: i for i, eid in enumerate(street_ids)}
    street_tree = shapely.STRtree(street_lines)
    max_penalty = max(type_penalty.values())

    # ---- buildings, to keep connectors from crossing foreign buildings
    building_id_list = [b["id"] for b in building_data]
    building_tree = shapely.STRtree([b["model"]["geometry"] for b in building_data])
    plot_buildings: dict[int, set[int]] = {p["id"]: set(p["house_buildings"]) for p in plots_data}

    # ---- choose an edge per house: smallest distance * penalty
    assignments: dict[EdgeId_int, list[tuple[NodeId_int, float]]] = defaultdict(list)

    for house in house_nodes:

        pt = Point(house["coord"])

        nearest = street_tree.query_nearest(pt)
        if len(nearest) == 0:
            continue
        d_min = pt.distance(street_lines[nearest[0]])

        # any edge further than d_min * max_penalty can never win
        candidates = street_tree.query(pt, predicate="dwithin", distance=d_min * max_penalty + 1e-6)
        scored = sorted(
            (pt.distance(street_lines[k]) * type_penalty.get(streets_by_id[street_ids[k]]["type"], max_penalty), k)
            for k in candidates
        )

        chosen = scored[0][1]
        assignments[street_ids[chosen]].append((house["node_id"], street_lines[chosen].project(pt)))
        # if house["node_id"] == 3728 or house["node_id"] == 3748 or house["node_id"] == 3749:
        #     print(house)
        #     print(scored)
        #     print(chosen)
        #     print(assignments[street_ids[chosen]])

    # ---- split each matched edge, keeping its type, and wire the houses
    for edge_id, matches in assignments.items():
        street = streets_by_id[edge_id]
        street_type = street["type"]
        line = street_lines[street_index_of[edge_id]]
        start_node_id, end_node_id = street["node_ids"]

        used_coords: dict[Coord2D, NodeId_int] = {}
        prev_node_id: NodeId_int = start_node_id

        for house_node_id, s_raw in sorted(matches, key=lambda m: m[1]):
            binned_dist, position = quantize_to_regular_bins(s_raw, line.length, snap_guard=0.2)

            if position == "start":
                attach_node_id = start_node_id
            elif position == "end":
                attach_node_id = end_node_id
            else:
                p = line.interpolate(binned_dist)
                coord: Coord2D = (p.x, p.y)

                if coord in used_coords:
                    attach_node_id = used_coords[coord]
                else:
                    attach_node_id = ids.node()
                    new_node = StreetNode(node_id=attach_node_id, coord=coord, degree=-1)
                    nodes.append(new_node)
                    nodes_by_id[attach_node_id] = new_node
                    used_coords[coord] = attach_node_id

                    # piece of the original street up to the new node keeps the street type
                    streets.append(StreetEdge(
                        edge_id=ids.edge(),
                        node_ids=(prev_node_id, attach_node_id),
                        type=street_type,
                    ))
                    prev_node_id = attach_node_id

                    # the original edge now covers the remaining piece
                    street["node_ids"] = (prev_node_id, end_node_id)

            # house -> street
            streets.append(StreetEdge(
                edge_id=ids.edge(),
                node_ids=(attach_node_id, house_node_id),
                type="house_conn",
            ))

            # side buildings -> main house
            for side_node_id in house_to_side[house_node_id]:
                streets.append(StreetEdge(
                    edge_id=ids.edge(),
                    node_ids=(house_node_id, side_node_id),
                    type="house_conn",
                ))

    return building_to_node,
