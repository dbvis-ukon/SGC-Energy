from collections import defaultdict

import geopandas as gpd
from shapely import LineString, Point

from app.processing.data_graph_simplification.street_helper_types import StreetNode, StreetEdge, HouseNode
from app.processing.data_matching.plots.cleaned_building_types import CleanPlotData, CleanBuildingData
from app.processing.data_parsing import LOCALIZED_CRS
from app.processing.data_parsing.grid.grid_types.custom_STRtree import quantize_to_regular_bins
from app.processing.data_parsing.grid.grid_types.graph_types import NodeId_int, Coord, EdgeId_int


def centroid_coord(geometry) -> tuple[float, float]:
    c = geometry.centroid
    return c.x, c.y


def add_house_nodes(
        plots_data: list[CleanPlotData],
        buildings_by_id: dict[int, CleanBuildingData],
        nodes: list[StreetNode],
) -> tuple[list[NodeId_int], list[NodeId_int], dict[NodeId_int, list[NodeId_int]]]:
    new_house_node_ids: list[NodeId_int] = []
    new_side_node_ids: list[NodeId_int] = []
    house_to_side: dict[NodeId_int, list[NodeId_int]] = defaultdict(list)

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

        if curr_main_building_id != -1:
            # main building point
            new_street_node = HouseNode(
                node_id=NodeId_int(len(nodes)),
                coord=centroid_coord(buildings_by_id[curr_main_building_id]["model"]["geometry"].centroid),
                degree=-1,
                plot_id=plot["id"],
                is_main=True,
            )
            nodes.append(new_street_node)
            new_house_node_ids.append(new_street_node["node_id"])

            # side buildings
            for b_id in [b_id for b_id in house_building_ids if b_id != curr_main_building_id]:
                new_side_node = HouseNode(
                    node_id=NodeId_int(len(nodes)),
                    coord=centroid_coord(buildings_by_id[b_id]["model"]["geometry"].centroid),
                    degree=-1,
                    plot_id=plot["id"],
                    is_main=False,
                )
                nodes.append(new_side_node)
                new_side_node_ids.append(new_side_node["node_id"])
                house_to_side[new_street_node["node_id"]].append(new_side_node["node_id"])

    return new_house_node_ids, new_side_node_ids, house_to_side


def snap_point_to_line(pt: Point, line: LineString) -> float:
    s = line.project(pt)
    return s


def connect_houses(
        plots_data: list[CleanPlotData],
        building_data: list[CleanBuildingData],
        nodes: list[StreetNode],
        streets: list[StreetEdge],
        nodes_by_id: dict[int, StreetNode]
):
    buildings_by_id = {b["id"]: b for b in building_data}

    print(len(nodes))

    # rest is added in place
    house_node_ids, side_node_ids, house_to_side = add_house_nodes(plots_data, buildings_by_id, nodes)
    house_nodes: list[StreetNode | HouseNode] = [n for n in nodes if n["node_id"] in house_node_ids]

    # prepare street edges as gdf:
    edge_data = {}

    for row in streets:
        curr_edge_id = row["edge_id"]
        coords = [nodes_by_id[a]["coord"] for a in row["node_ids"]]

        edge_data[curr_edge_id] = {
            "geometry": LineString(coords),
            "type": row["type"],
            "edge_id": row["edge_id"]  # optional but useful
        }

    streets_gdf = gpd.GeoDataFrame(
        edge_data.values(),
        geometry="geometry",
        crs=LOCALIZED_CRS
    )
    house_points_gdf = gpd.GeoDataFrame(
        house_nodes,
        geometry=[Point(xy) for xy in [node["coord"] for node in house_nodes]],
        crs=LOCALIZED_CRS,
    )

    matched = gpd.sjoin_nearest(
        house_points_gdf,
        streets_gdf,
        how="left",
        distance_col="dist_to_edge",
    )

    for edge_id, match_group in matched.groupby("edge_id"):
        curr_edge_id = int(str(edge_id))  # Ew, thanks DataFrame
        curr_street = streets[curr_edge_id]
        matched_line: LineString = edge_data[curr_edge_id]["geometry"]
        curr_start_node_id, curr_end_node_id = streets[curr_edge_id]["node_ids"]

        valid_matches = []
        seen_house_ids = set()

        for idx, row in match_group.iterrows():
            # print(row)
            matched_point_id = row["node_id"]
            matched_point = row["geometry"]

            s_raw = snap_point_to_line(matched_point, matched_line)
            binned_dist_on_line, position = quantize_to_regular_bins(s_raw, matched_line.length, snap_guard=0.2)

            if position == "start":
                new_point_on_line: Coord = (matched_line.coords[0][0], matched_line.coords[0][1])
                known_id = curr_start_node_id
            elif position == "end":
                new_point_on_line: Coord = (matched_line.coords[-1][0], matched_line.coords[-1][1])
                known_id = curr_end_node_id
            else:
                new_point: Point = matched_line.interpolate(binned_dist_on_line)
                new_point_on_line: Coord = (new_point.coords[0][0], new_point.coords[0][1])
                known_id = None

            valid_matches.append({
                "house_id": matched_point_id,
                "new_coord": new_point_on_line,
                "dist_from_endpoint": s_raw,  # use raw to later sort properly
                "known_id": known_id,
            })

            seen_house_ids.add(matched_point_id)

        if len(valid_matches) == 0:
            continue

        sorted_matches = sorted(valid_matches, key=lambda r: r["dist_from_endpoint"])

        used_coords: dict[Coord, NodeId_int] = {}
        prev_node_id: NodeId_int = curr_start_node_id
        print(sorted_matches)

        # old line gets reassigned and we add new edges
        for match in sorted_matches:

            if match["new_coord"] in used_coords.keys():
                new_node_id = used_coords[match["new_coord"]]
                # no rewire necessary
            else:
                new_node_id = NodeId_int(len(nodes))
                new_node = StreetNode(
                    node_id=new_node_id,
                    coord=match["new_coord"],
                    degree=-1
                )
                nodes.append(new_node)
                used_coords[match["new_coord"]] = new_node_id

                # add new segment:
                new_street_edge = StreetEdge(
                    edge_id=EdgeId_int(len(streets)),
                    node_ids=(prev_node_id, new_node_id),
                    type="house_conn"
                )
                streets.append(new_street_edge)

                prev_node_id = new_node_id

                # rewire to the new previous as that's the last point we added in between
                curr_street["node_ids"] = (prev_node_id, curr_end_node_id)

            # wire house to the new node
            house_node_id = match["house_id"]
            new_edge = StreetEdge(
                edge_id=EdgeId_int(len(streets)),
                node_ids=(new_node_id, house_node_id),
                type="house_conn"
            )
            streets.append(new_edge)

            # connect all the internal/ side nodes inside the plot to the main/ house node
            for side_node_id in house_to_side[house_node_id]:
                new_internal_edge = StreetEdge(
                    edge_id=EdgeId_int(len(streets)),
                    node_ids=(house_node_id, side_node_id),
                    type="house_conn"
                )
                streets.append(new_internal_edge)
