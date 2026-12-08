import xml.etree.ElementTree as XmlElemTree
from collections import defaultdict

import geopandas as gpd
from rtree import index as rindex
from shapely import Point

from app.data_models.base_data_types import NodeId_int, EdgeId_int
from app.processing.data_parsing.boundary.boundary_types import BoundaryData
from app.processing.data_parsing.grid.grid_geometry_categorization_helper import round_geometry, get_node_pair
from app.processing.data_parsing.osm.osm_graph_types import OSMNode, OSMEdge
from app.processing.geo_helper import WGS84_CRS, LOCALIZED_CRS


def extract_point_coords(
        root: XmlElemTree.Element,
        local_boundary: BoundaryData,
        radius=0.5
) -> tuple[dict[int, OSMNode], dict[int, int]]:
    point_data = [
        {
            "node_id": node.attrib["id"],
            "geometry": Point(float(node.attrib["lon"]), float(node.attrib["lat"]))
        }

        for node in root.findall("node")
        if "lon" in node.attrib and "lat" in node.attrib
    ]

    # use gdf only for coordinate projection, rounding and filtering to localized boundary
    node_coord_gdf = gpd.GeoDataFrame(point_data, crs=WGS84_CRS)  # because we only have the lat lon at first
    node_coord_gdf = node_coord_gdf.to_crs(LOCALIZED_CRS)  # UTM in meters
    node_coord_gdf = node_coord_gdf[
        node_coord_gdf.intersects(local_boundary["geometry"])]  # filter to local coords only
    round_geometry(node_coord_gdf)

    # Dynamic R-tree index for representative points
    p = rindex.Property()
    p.dimension = 2
    idx = rindex.Index(properties=p)

    reps: list[tuple[float, float]] = []  # rep_id -> (x, y)
    old_to_new_id: dict[int, int] = {}
    nodes: dict[int, OSMNode] = {}

    r2 = radius * radius
    new_node_idx = 0

    # Single pass: assign each point to nearest rep within radius, else create new rep
    for row in node_coord_gdf.itertuples(index=False):
        old_id = int(row.node_id)
        x = float(row.geometry.x)
        y = float(row.geometry.y)

        # Candidate reps in the radius bbox
        candidates = list(idx.intersection((x - radius, y - radius, x + radius, y + radius)))
        best_rep = None
        best_d2 = None

        for rid in candidates:
            rx, ry = reps[rid]
            dx = x - rx
            dy = y - ry
            d2 = dx * dx + dy * dy
            if d2 <= r2 and (best_d2 is None or d2 < best_d2):
                best_d2 = d2
                best_rep = rid

        if best_rep is not None:
            # Join existing cluster
            old_to_new_id[old_id] = best_rep
        else:
            # Create new representative node
            node_id = new_node_idx
            rep_id = node_id  # same value, but conceptually clearer
            reps.append((x, y))
            idx.insert(rep_id, (x, y, x, y))  # insert as a point bbox

            new_osm_node = OSMNode(
                node_id=NodeId_int(node_id),
                coord=(x, y),
                is_junction=False  # will be updated later when we have the edge information!
            )
            nodes[node_id] = new_osm_node

            old_to_new_id[old_id] = node_id
            new_node_idx += 1

    return nodes, old_to_new_id


def extract_streets(
        root: XmlElemTree.Element,
        osm_nodes: dict[int, OSMNode],
        osm_id_to_node: dict[int, int],
        wanted_street_types
) -> tuple[dict[int, OSMNode], list[OSMEdge]]:
    street_segments: list[OSMEdge] = []
    adj: dict[NodeId_int, list[NodeId_int]] = defaultdict(list)
    segment_id = 0

    for way in root.findall("way"):
        tags = {tag.attrib["k"]: tag.attrib["v"] for tag in way.findall("tag")}

        highway_value_type = tags.get("highway")

        if highway_value_type is not None and highway_value_type in wanted_street_types:
            node_refs: list[int] = [int(nd.attrib["ref"]) for nd in way.findall("nd")]

            if len(node_refs) <= 1:
                continue

            for ref_1, ref_2 in list(zip(node_refs, node_refs[1:])):

                try:
                    node_1_id = NodeId_int(osm_id_to_node[ref_1])
                    node_2_id = NodeId_int(osm_id_to_node[ref_2])

                    curr_node_pair = get_node_pair(node_1_id, node_2_id)

                    # create very basic edge
                    new_osm_edge = OSMEdge(
                        edge_id=EdgeId_int(segment_id),
                        node_ids=curr_node_pair,
                        type=highway_value_type,
                        name=tags.get("name"),
                    )

                    street_segments.append(new_osm_edge)
                    segment_id += 1

                    adj[node_1_id].append(node_2_id)
                    adj[node_2_id].append(node_1_id)

                except KeyError:
                    continue

    for node in osm_nodes.values():
        # having degree of at least 3
        if len(adj[node["node_id"]]) > 2:
            node["is_junction"] = True  # now that we know how many connections the nodes have

    validate_streets(osm_nodes, street_segments)

    return osm_nodes, street_segments


def validate_streets(
        nodes: dict[int, OSMNode],
        edges: list[OSMEdge],
) -> tuple[dict[int, OSMNode], list[OSMEdge]]:
    # --- Build edge lookup for tracking which edges belong to each component ---
    node_to_edges: dict[NodeId_int, list[OSMEdge]] = defaultdict(list)
    for edge in edges:
        u, v = edge["node_ids"]
        node_to_edges[u].append(edge)
        node_to_edges[v].append(edge)

    # --- DFS: collect full components (nodes + edges) in one pass ---
    visited_nodes: set[NodeId_int] = set()
    visited_edges: set[EdgeId_int] = set()
    components: list[tuple[list[OSMNode], list[OSMEdge]]] = []

    for start_id in node_to_edges.keys():
        if start_id in visited_nodes:
            continue

        comp_nodes: list[OSMNode] = []
        comp_edges: list[OSMEdge] = []

        stack = [start_id]
        while stack:
            node_id = stack.pop()
            if node_id in visited_nodes:
                continue
            visited_nodes.add(node_id)
            comp_nodes.append(nodes[node_id])

            for edge in node_to_edges[node_id]:
                if edge["edge_id"] not in visited_edges:
                    visited_edges.add(edge["edge_id"])
                    comp_edges.append(edge)

                neighbor_id = edge["node_ids"][1] if edge["node_ids"][0] == node_id else edge["node_ids"][0]
                if neighbor_id not in visited_nodes:
                    stack.append(neighbor_id)

        components.append((comp_nodes, comp_edges))

    if len(components) > 1:
        sizes = [(len(n), len(e)) for n, e in components]
        print(f"Found {len(components)} components with (nodes, edges): {sizes} — keeping largest.")

    # --- Keep largest, reindex in one shot ---
    largest_nodes, largest_edges = max(components, key=lambda c: len(c[0]))

    old_to_new_node: dict[NodeId_int, NodeId_int] = {
        node["node_id"]: NodeId_int(i) for i, node in enumerate(largest_nodes)
    }

    new_nodes: dict[int, OSMNode] = {
        new_id: OSMNode(node_id=NodeId_int(new_id), coord=node["coord"], is_junction=node["is_junction"])
        for new_id, node in enumerate(largest_nodes)
    }

    new_edges: list[OSMEdge] = [
        OSMEdge(
            edge_id=EdgeId_int(i),
            node_ids=(old_to_new_node[e["node_ids"][0]], old_to_new_node[e["node_ids"][1]]),
            type=e["type"],
            name=e["name"],
        )
        for i, e in enumerate(largest_edges)
    ]

    return new_nodes, new_edges
