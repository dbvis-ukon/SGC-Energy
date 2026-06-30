import math
from collections import defaultdict
from pathlib import Path
from typing import TypedDict, Optional

import geopandas as gpd
from matplotlib import pyplot as plt
from scipy.spatial import KDTree
from shapely import LineString, Point

from app.config.base_paths import CACHE_PATH
from app.processing.caching.cache_helper import validate_cache, read_cached_files, write_cached_files, \
    save_cache_hash, dev_invalidate_cache_from_meta_file
from app.processing.data_clustering.cluster_types import Cluster, ClusterId_int
from app.processing.data_clustering.power_grid_clustering import FILE_NAME_ABSTRACT_CLUSTER
from app.processing.data_parsing.grid.grid_types.custom_STRtree import quantize_to_regular_bins
from app.processing.data_parsing.grid.grid_types.graph_types import GridEdge, NodeId_int, NodeToBuildingsMapType, \
    EdgeId_int, Coord, BuildingId_str
from app.processing.data_parsing.osm.osm_parser import FILEPATH_LOCALIZED_OSM_NODES, FILEPATH_LOCALIZED_OSM_EDGES
from app.processing.graph_config import LV_TRANSFORMER_KEY, LV_DISTRIBUTION_KEY

# Debug
DEBUG_FLAG: bool = False

CACHE_NAME = "abstract_graph_data"
FILE_NAME_ABSTRACT_GRAPH_NODES = 'abstract_graph_nodes'
FILE_NAME_ABSTRACT_GRAPH_EDGES = 'abstract_graph_edges'
FILE_NAME_CLUSTER_TO_ABSTRACT_EDGES = 'cluster_to_abstract_edges_map'
FILE_NAME_ABSTRACT_EDGES_TO_Cluster = 'abstract_edge_to_cluster_map'
FILE_NAME_CLUSTER_TO_HOUSES = 'cluster_to_houses_map'
FILE_NAME_HOUSE_TO_CLUSTER = 'house_to_cluster_map'


class AbsNode(TypedDict):
    node_id: NodeId_int
    name: str
    coord: Coord
    grid_node_id: Optional[list[NodeId_int]]


class AbsEdge(TypedDict):
    edge_id: EdgeId_int
    node_ids: tuple[NodeId_int, NodeId_int]


class AbsHouse(TypedDict):
    house_id: BuildingId_str
    coord: Coord


type ClusterToAbsEdges = dict[ClusterId_int, list[EdgeId_int]]
type AbsEdgeToClusters = dict[EdgeId_int, list[ClusterId_int]]
type ClusterToHouses = dict[ClusterId_int, list[BuildingId_str]]
type HouseToCluster = dict[BuildingId_str, ClusterId_int]  # every house has a unique cluster, contrary to edges!


def create_clustered_graph(houses: gpd.GeoDataFrame,
                           grid_nodes: gpd.GeoDataFrame,
                           osm_nodes: gpd.GeoDataFrame,
                           osm_edges: list[GridEdge],
                           clusters: list[Cluster],
                           node_to_house: NodeToBuildingsMapType
                           ) -> tuple[
    list[AbsNode], list[AbsEdge], ClusterToAbsEdges, AbsEdgeToClusters, ClusterToHouses, HouseToCluster]:
    # Filter to houses that have a node or are affiliated to one and thus a cluster
    original_consumer_nodes: set[NodeId_int] = {x for x in node_to_house.keys()}

    # extract important node ids for traversal
    house_midpoints: dict[BuildingId_str, AbsHouse] = {}
    house_midpoint_geoms = []

    for _, node in grid_nodes.iterrows():

        new_node_id = node["node_id"]
        if new_node_id in original_consumer_nodes:
            connected_house_ids = node_to_house[new_node_id]

            for house_id in connected_house_ids:
                curr_house = houses[houses["unique_building_id"] == house_id]
                curr_point: Point = curr_house.geometry.representative_point().iloc[
                    0]  # centroid] # falls outside the shape!

                new_house: AbsHouse = {
                    "house_id": house_id,
                    "coord": (curr_point.x, curr_point.y)
                }
                house_midpoints[house_id] = new_house
                house_midpoint_geoms.append({"house_id": house_id, "house_pt": curr_point})

    # set base graph from osm streets
    wanted_nodes_set = set()
    wanted_edges_set = set()
    old_node_id_to_new: dict[NodeId_int, NodeId_int] = dict()
    base_nodes: dict[NodeId_int, AbsNode] = dict()
    index = 0
    for _, node in osm_nodes.iterrows():
        new_node_id = node["id"]
        if new_node_id in wanted_nodes_set:
            new_node_id = NodeId_int(index)
            old_node_id_to_new[node["id"]] = new_node_id

            new_abstract_node: AbsNode = {
                "node_id": new_node_id,
                "name": "street",
                "coord": (float(node.geometry.x), float(node.geometry.y)),
                "grid_node_id": None
            }

            base_nodes[new_node_id] = new_abstract_node
            index += 1
    base_edges: dict[EdgeId_int, AbsEdge] = dict()
    new_render_edges = []
    new_edge_id: EdgeId_int = EdgeId_int(0)
    for _, edge in enumerate(osm_edges):
        if edge["edge_id"] in wanted_edges_set:
            new_node_ids = (NodeId_int(old_node_id_to_new.get(edge["node_ids"][0])),
                            NodeId_int(old_node_id_to_new.get(edge["node_ids"][1])))

            new_edge: AbsEdge = {
                'node_ids': new_node_ids,
                "edge_id": new_edge_id
            }

            base_edges[new_edge_id] = new_edge
            new_edge_id += 1

            new_render_edges.append({
                "edge_id": new_edge["edge_id"],
                "geometry": LineString([base_nodes[new_node_ids[0]]["coord"],
                                        base_nodes[new_node_ids[1]]["coord"]]),
            })

    lines_gdf = gpd.GeoDataFrame(new_render_edges, geometry="geometry", crs=grid_nodes.crs)
    house_midpoints_gdf = gpd.GeoDataFrame(house_midpoint_geoms, geometry="house_pt", crs=osm_nodes.crs)

    # print("nodes and edges:")
    # print(len(base_nodes), len(base_edges))
    # print(len(house_midpoints_gdf), len(lines_gdf))

    assert house_midpoints_gdf.crs == lines_gdf.crs, "CRS of GeoDataFrames do not match!"

    matched = gpd.sjoin_nearest(
        house_midpoints_gdf[["house_id", "house_pt"]],
        lines_gdf.assign(edge_geom=lines_gdf["geometry"])[["edge_id", "geometry", "edge_geom"]],
        how="left",
        distance_col="dist_to_edge",
    )

    # print(len(matched))

    def snap_point_to_line(pt: Point, line: LineString) -> float:
        s = line.project(pt)
        return s

    seen_houses: set[str] = set()
    house_to_abs_node: dict[str, NodeId_int] = dict()

    for curr_edge_id in list(base_edges.keys()):  # create a copy since we append to base_edges in the loop!
        edge = base_edges[curr_edge_id]
        curr_matches = matched[matched["edge_id"] == curr_edge_id].to_dict(orient="records")  # group by current edge
        curr_start_node_id, curr_end_node_id = edge["node_ids"]

        if not curr_matches:
            continue

        valid_matches = []

        # collect matches grouped by the edge they want to connect to and order them so we can iterate cleanly later
        for match in curr_matches:

            curr_line = match["edge_geom"]
            curr_house_id = match["house_id"]
            if not curr_house_id in seen_houses:

                s_raw = snap_point_to_line(match["house_pt"], match["edge_geom"])
                binned_dist_on_line, position = quantize_to_regular_bins(s_raw, curr_line.length, snap_guard=0.2)

                if position == "start":
                    new_point_on_line: tuple[float, float] = curr_line.coords[0]
                    known_id = curr_start_node_id
                elif position == "end":
                    new_point_on_line: tuple[float, float] = curr_line.coords[-1]
                    known_id = curr_end_node_id
                else:
                    new_point: Point = curr_line.interpolate(binned_dist_on_line)
                    new_point_on_line: tuple[float, float] = tuple(new_point.coords[0])
                    known_id = None

                valid_matches.append({
                    "house_id": match["house_id"],
                    "new_coord": new_point_on_line,
                    "dist_from_endpoint": s_raw,  # use raw to later sort properly
                    "known_id": known_id,
                })

                seen_houses.add(curr_house_id)

        if len(valid_matches) == 0:
            continue

        sorted_matches = sorted(valid_matches, key=lambda r: r["dist_from_endpoint"])

        new_node_id: NodeId_int = NodeId_int(len(base_nodes))
        new_edge_id: EdgeId_int = EdgeId_int(len(base_edges))
        seen_coords: dict[Coord, NodeId_int] = dict()

        for match in sorted_matches:

            new_coord = match["new_coord"]

            if match["known_id"] is not None:

                new_house_node: AbsNode = {
                    "node_id": new_node_id,
                    "name": match["house_id"],
                    "coord": house_midpoints[match["house_id"]]["coord"],
                    "grid_node_id": None
                }
                base_nodes[new_node_id] = new_house_node
                house_to_abs_node[new_house_node['name']] = new_node_id
                new_node_id += 1

                new_edge: AbsEdge = {
                    "node_ids": (new_house_node["node_id"], match["known_id"]),
                    # could be either curr_start_node_id or curr_end_node_id, but we determined that earlier
                    "edge_id": new_edge_id
                }
                base_edges[new_edge_id] = new_edge
                new_edge_id += 1

            else:
                # create two new nodes for the house and the new junction in the existing edge
                new_house_node: AbsNode = {
                    "node_id": new_node_id,
                    "name": match["house_id"],
                    "coord": house_midpoints[match["house_id"]]["coord"],
                    "grid_node_id": None
                }
                base_nodes[new_node_id] = new_house_node
                house_to_abs_node[new_house_node['name']] = new_node_id
                new_node_id += 1

                junction_node_id = seen_coords.get(new_coord, None)

                if junction_node_id is None:
                    new_junction_node: AbsNode = {
                        "node_id": new_node_id,
                        "name": "street",
                        "coord": new_coord,
                        "grid_node_id": None
                    }
                    base_nodes[new_node_id] = new_junction_node
                    new_node_id += 1

                    seen_coords[new_coord] = new_junction_node["node_id"]
                    junction_node_id = new_junction_node["node_id"]

                # rewire edges
                new_line_edge: AbsEdge = {
                    "node_ids": (curr_start_node_id, junction_node_id),
                    "edge_id": new_edge_id,
                }
                base_edges[new_edge_id] = new_line_edge
                new_edge_id += 1

                # add the regular house edge
                new_house_edge: AbsEdge = {
                    "node_ids": (new_house_node["node_id"], junction_node_id),
                    "edge_id": new_edge_id,
                }
                base_edges[new_edge_id] = new_house_edge
                new_edge_id += 1

                # now carefully update the existing edge
                base_edges[curr_edge_id]["node_ids"] = (junction_node_id, curr_end_node_id)
                curr_start_node_id = junction_node_id  # for the next iteration

    new_render_edges = []  # reset
    # print(f"edges: {len(base_edges)}")
    for edge in base_edges.values():
        node_ids = edge["node_ids"]
        new_render_edges.append({
            "edge_id": edge["edge_id"],
            "geometry": LineString([base_nodes[node_ids[0]]["coord"],
                                    base_nodes[node_ids[1]]["coord"]]),
        })

    edges_gdf = gpd.GeoDataFrame(new_render_edges, geometry="geometry", crs=grid_nodes.crs)

    # map provider nodes into the network but only on street nodes!
    street_node_ids: list[NodeId_int] = [x["node_id"] for x in base_nodes.values() if x["name"] == "street"]
    street_node_coords: list[Coord] = [base_nodes[nid]["coord"] for nid in street_node_ids]
    provider_nodes = grid_nodes[grid_nodes["type"].isin([LV_TRANSFORMER_KEY, LV_DISTRIBUTION_KEY])]
    provider_node_to_street: dict[NodeId_int, NodeId_int] = dict()

    tree = KDTree(street_node_coords)

    for prov_id, prov_row in provider_nodes.iterrows():
        px, py = prov_row.geometry.x, prov_row.geometry.y
        dist, idx = tree.query((px, py))

        nearest_street_id = street_node_ids[idx]

        providers = base_nodes[nearest_street_id].get("grid_node_id")

        # update the street node with the provider reference, just to make sure
        if providers is None:
            base_nodes[nearest_street_id]["grid_node_id"] = [prov_row["node_id"]]
            base_nodes[nearest_street_id]["name"] = "Trafo" if (prov_row["type"] == LV_TRANSFORMER_KEY) else "Verteiler"
        else:
            providers.append(prov_row["node_id"])

        provider_node_to_street[prov_row["node_id"]] = nearest_street_id

    # now go over the clusters consumer nodes and track every edge id we need to traverse to reach the provider nodes,
    # this will create a set of ids we later want to highlight for the entire cluster

    adj = defaultdict(list)
    for eid, edge in base_edges.items():
        u, v = edge["node_ids"]
        a = base_nodes[u]["coord"]
        b = base_nodes[v]["coord"]

        length = math.hypot(a[0] - b[0], a[1] - b[1])

        adj[u].append((v, eid, length))
        adj[v].append((u, eid, length))  # undirected

    import heapq

    def dijkstra_tree(start: int, adj: dict[int, list[tuple[int, int, float]]]):
        # distance map
        dist = {start: 0.0}
        # parent[node] = (prev_node, via_edge)
        parent: dict[int, tuple[Optional[int], Optional[int]]] = {start: (None, None)}
        # priority queue of (distance, node_id)
        pq = [(0.0, start)]

        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue  # stale entry

            for v, eid, w in adj[u]:
                nd = d + w
                if v not in dist or nd < dist[v]:
                    dist[v] = nd
                    parent[v] = (u, eid)
                    heapq.heappush(pq, (nd, v))

        return parent, dist

    def edges_to_consumers(provider_id, consumer_ids, adj):
        parent, dist = dijkstra_tree(provider_id, adj)
        used_edges = set()

        for c in consumer_ids:
            if c in parent:
                curr = c
                while parent[curr][0] is not None:
                    prev, eid = parent[curr]
                    used_edges.add(eid)
                    curr = prev

        return used_edges

    # Testing on individual instances
    # curr_provider_ids = [649,
    #                     80]
    # consumer_ids = {660, 650, 502, 644, 646, 654, 666, 642, 648}
    # curr_provider_id = curr_provider_ids[0]
    # cluster_edges = edges_to_consumers(curr_provider_id, consumer_ids, adj)
    #
    # curr_provider_id = curr_provider_ids[1]
    # cluster_edges |= edges_to_consumers(curr_provider_id, consumer_ids, adj)
    #
    # nodes_gdf = nodes_gdf = gpd.GeoDataFrame(base_nodes.values(), geometry=[Point(c) for c in (n["coord"] for n in base_nodes.values())],crs=grid_nodes.crs,)

    # cluster_id -> abstract edges
    cluster_to_abs_edges: ClusterToAbsEdges = defaultdict(list)

    # abstract edge -> cluster
    abs_edge_to_cluster: AbsEdgeToClusters = defaultdict(list)

    # cluster_id -> houses
    cluster_to_houses: ClusterToHouses = defaultdict(list)

    # house: building_id -> cluster
    house_to_cluster: HouseToCluster = dict()

    for cluster in clusters:
        curr_cluster_id = cluster["id"]

        providers = cluster["providers"]
        abs_provider_ids = [provider_node_to_street[x] for x in providers]

        consumers = [building_id for consumer_id in cluster["consumers"] for building_id in node_to_house[consumer_id]]
        abs_consumer_node_ids = [house_to_abs_node[building_str] for building_str in consumers]

        abs_edges_for_cluster: set[EdgeId_int] = set()

        for provider_id in abs_provider_ids:
            abs_edges_for_cluster |= edges_to_consumers(provider_id, abs_consumer_node_ids, adj)

        # add all the mappings
        cluster_to_abs_edges[curr_cluster_id] = list(abs_edges_for_cluster)

        cluster_to_houses[curr_cluster_id] = consumers

        for edge_id in abs_edges_for_cluster:
            abs_edge_to_cluster[edge_id].append(curr_cluster_id)

        for house_id in consumers:
            house_to_cluster[house_id] = curr_cluster_id

    if DEBUG_FLAG and False:
        print("plotting...     \n\n\nThis might take a while...")

        fig, ax = plt.subplots(figsize=(20, 20))
        # Background
        # plots[plots['has_housing']].plot(ax=ax, color='lightblue', edgecolor='gray', alpha=0.2)
        houses.plot(ax=ax, color='green', edgecolor='gray', alpha=0.2)
        # grid_nodes[grid_nodes["node_id"].isin(node_to_coord.keys())].plot(ax=ax, color='violet', edgecolor='gray', alpha=0.8, markersize=50)
        house_midpoints_gdf.plot(ax=ax, color='blue', edgecolor='gray', alpha=0.8)

        # edges_gdf[edges_gdf["edge_id"].isin(cluster_edges)].plot(ax=ax, color='red', edgecolor='gray', alpha=0.4)
        edges_gdf.plot(ax=ax, color='red', edgecolor='gray', alpha=0.4)
        # nodes_gdf[nodes_gdf["node_id"].isin(curr_provider_ids)].plot(ax=ax, color='violet', edgecolor='gray', alpha=0.8, markersize=50)

        fig.show()

    # return maps from building to clusterId and from abstract edge to all clusterIds that use this edge
    return list(base_nodes.values()), list(
        base_edges.values()), cluster_to_abs_edges, abs_edge_to_cluster, cluster_to_houses, house_to_cluster


def load_abstract_cluster_data(
        houses: gpd.GeoDataFrame,
        grid_nodes: gpd.GeoDataFrame,
        osm_nodes: gpd.GeoDataFrame,
        osm_edges: list[GridEdge],
        clusters: list[Cluster],
        node_to_house: NodeToBuildingsMapType
):
    # As this is not from a raw data source, we set the input to the cached files from the grid, BUT we don't read them.
    # We use them to verify our cache, the grid data comes from the parameter/ data store at this point in time.
    raw_file_names: list[Path] = []
    raw_file_idents = [FILEPATH_LOCALIZED_OSM_NODES, FILEPATH_LOCALIZED_OSM_EDGES, FILE_NAME_ABSTRACT_CLUSTER]
    raw_data_path = CACHE_PATH

    # extensions in order of preference
    exts = [".parquet", ".csv", ".json", ".json.gz"]

    for name in raw_file_idents:
        for ext in exts:
            candidate = CACHE_PATH / f"{name}{ext}"
            if candidate.exists():
                raw_file_names.append(candidate)
                break
        else:
            raise FileNotFoundError(f"No cached file found for '{name}'")

    cache_file_names: list[str] = [FILE_NAME_ABSTRACT_GRAPH_NODES,
                                   FILE_NAME_ABSTRACT_GRAPH_EDGES,
                                   FILE_NAME_CLUSTER_TO_ABSTRACT_EDGES,
                                   FILE_NAME_ABSTRACT_EDGES_TO_Cluster,
                                   FILE_NAME_CLUSTER_TO_HOUSES,
                                   FILE_NAME_HOUSE_TO_CLUSTER]

    # verify cache integrity and only load it when it's valid!
    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME, raw_data_path, raw_file_names, cache_file_names)
    if is_valid:
        cached_data = read_cached_files(cache_file_names)

        curr_abstract_graph_nodes = cached_data[FILE_NAME_ABSTRACT_GRAPH_NODES]
        curr_abstract_graph_edges = cached_data[FILE_NAME_ABSTRACT_GRAPH_EDGES]
        cluster_to_abs_edge = cached_data[FILE_NAME_CLUSTER_TO_ABSTRACT_EDGES]
        abs_edge_to_cluster = cached_data[FILE_NAME_ABSTRACT_EDGES_TO_Cluster]
        cluster_to_houses = cached_data[FILE_NAME_CLUSTER_TO_HOUSES]
        house_to_cluster = cached_data[FILE_NAME_HOUSE_TO_CLUSTER]
    else:
        # Recalculate
        (curr_abstract_graph_nodes,
         curr_abstract_graph_edges,
         cluster_to_abs_edge,
         abs_edge_to_cluster,
         cluster_to_houses,
         house_to_cluster) = create_clustered_graph(houses,
                                                    grid_nodes,
                                                    osm_nodes,
                                                    osm_edges,
                                                    clusters,
                                                    node_to_house)

        # Store to cache
        write_cached_files({
            FILE_NAME_ABSTRACT_GRAPH_NODES: curr_abstract_graph_nodes,
            FILE_NAME_ABSTRACT_GRAPH_EDGES: curr_abstract_graph_edges,
            FILE_NAME_CLUSTER_TO_ABSTRACT_EDGES: cluster_to_abs_edge,
            FILE_NAME_ABSTRACT_EDGES_TO_Cluster: abs_edge_to_cluster,
            FILE_NAME_CLUSTER_TO_HOUSES: cluster_to_houses,
            FILE_NAME_HOUSE_TO_CLUSTER: house_to_cluster,
        })

        # only after storing the newly processed file do we set the cache flag file for future runs
        save_cache_hash(CACHE_NAME, new_hash, new_meta)

    return (curr_abstract_graph_nodes,
            curr_abstract_graph_edges,
            cluster_to_abs_edge,
            abs_edge_to_cluster,
            cluster_to_houses,
            house_to_cluster)


if __name__ == "__main__":
    import time
    from app.processing.store.data_store import get_data_store, DataStore

    DEBUG_FLAG = True

    # prepare plot data s we can debug with a background map
    data_store: DataStore = get_data_store()
    data_store.load_all()

    curr_houses: gpd.GeoDataFrame = data_store.plot_houses
    curr_grid_nodes: gpd.GeoDataFrame = data_store.grid_nodes
    curr_osm_nodes: gpd.GeoDataFrame = data_store.osm_points
    curr_osm_edges: list[GridEdge] = data_store.osm_edges
    curr_clusters: list[Cluster] = data_store.grid_clusters
    curr_node_to_house: NodeToBuildingsMapType = data_store.grid_node_to_building

    dev_invalidate_cache_from_meta_file(CACHE_NAME)

    start = time.time()
    load_abstract_cluster_data(curr_houses, curr_grid_nodes, curr_osm_nodes, curr_osm_edges, curr_clusters,
                               curr_node_to_house)
    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
