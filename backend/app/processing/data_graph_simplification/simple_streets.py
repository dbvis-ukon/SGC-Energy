import geopandas as gpd
from geopandas.sindex import SpatialIndex

from app.processing.caching.cache_helper import validate_cache, read_cached_files, write_cached_files, save_cache_hash, \
    dev_invalidate_cache_from_meta_file
from app.processing.data_graph_simplification.graph_helper.graph_debug_draw import draw_current_network
from app.processing.data_graph_simplification.house_connections.house_connection_helper import connect_houses
from app.processing.data_graph_simplification.simple_street_types import StreetEdge, StreetNode
from app.processing.data_graph_simplification.simplification.simplify_streets import simplify_street_network, \
    prune_dead_ends
from app.processing.data_matching.cleaned_building_types import CleanPlotData, CleanBuildingData
from app.processing.data_parsing.grid.grid_types.graph_types import NodeId_int
from app.processing.data_parsing.osm.osm_graph_types import OSMNode, OSMEdge
from app.processing.geo_helper import LOCALIZED_CRS

# Debug
DEBUG_FLAG: bool = False

CACHE_NAME = "street_network_data"
FILE_NAME_SIMPLE_STREET_NODES = 'simple_street_nodes'
FILE_NAME_SIMPLE_STREET_EDGES = 'simple_street_edges'
FILE_NAME_SIMPLE_STREET_BUILDING_MAP = 'simple_street_building_map'


def create_simplified_street_network_data(
        plots_data: list[CleanPlotData],
        building_data: list[CleanBuildingData],
        osm_nodes: list[OSMNode],
        osm_edges: list[OSMEdge]
) -> tuple[list[StreetNode], list[StreetEdge], dict[int, NodeId_int]]:
    # filtered_plots = []
    # for plot in plots_data:
    #     if plot['meta']['use'] in WANTED_STREET_PLOT_TYPES:
    #         filtered_plots.append(plot["model"])

    building_gdf = gpd.GeoDataFrame(
        [{"id": b["id"], "geometry": b["model"]["geometry"]} for b in building_data],
        geometry="geometry",
        crs=LOCALIZED_CRS
    )
    building_spatial_index: SpatialIndex = building_gdf.sindex
    building_geometries = building_gdf.geometry.values

    filtered_nodes, filtered_streets, nodes_by_id = simplify_street_network(
        osm_nodes,
        osm_edges,
        building_spatial_index,
        building_geometries,
        plots_data,
        building_data,
    )

    # filtered_nodes, filtered_streets, nodes_by_id = smooth_street_network(
    #     filtered_nodes,
    #     filtered_streets,
    #     nodes_by_id,
    #     building_spatial_index,
    # )

    # filtered_nodes, filtered_streets, nodes_by_id, _ = dfs_renumber(filtered_nodes, filtered_streets)

    building_to_node, = connect_houses(plots_data, building_data, filtered_nodes, filtered_streets, nodes_by_id)

    # prune dead ends
    valid_dead_ends: set[NodeId_int] = set(building_to_node.values())
    filtered_nodes, filtered_streets = prune_dead_ends(filtered_nodes, filtered_streets, valid_dead_ends)

    # filtered_nodes, filtered_streets, nodes_by_id, _ = dfs_renumber(filtered_nodes, filtered_streets)

    # Debug view
    if DEBUG_FLAG:
        print("Debug!")

        draw_current_network(
            plots_data,
            building_data,
            filtered_nodes,
            filtered_streets,
            nodes_by_id,
        )

    # return filtered_nodes, filtered_streets, building_to_node
    return filtered_nodes, filtered_streets, building_to_node


def load_simplified_street_network_data(
        plots_data: list[CleanPlotData],
        building_data: list[CleanBuildingData],
        osm_nodes: list[OSMNode],
        osm_edges: list[OSMEdge]
):
    # Derived data: no raw files. The cache is invalidated whenever the provided inputs change.
    input_params = {
        "plots_data": plots_data,
        "building_data": building_data,
        "osm_nodes": osm_nodes,
        "osm_edges": osm_edges,
    }
    cache_file_names: list[str] = [FILE_NAME_SIMPLE_STREET_NODES,
                                   FILE_NAME_SIMPLE_STREET_EDGES,
                                   FILE_NAME_SIMPLE_STREET_BUILDING_MAP]

    is_valid, new_hash, new_meta = validate_cache(
        CACHE_NAME,
        cache_data_filenames=cache_file_names,
        input_params=input_params,
        store_input_params=False,
    )
    if is_valid:
        cached_data = read_cached_files(cache_file_names)
        street_nodes = cached_data[FILE_NAME_SIMPLE_STREET_NODES]
        street_edges = cached_data[FILE_NAME_SIMPLE_STREET_EDGES]
        building_to_node = cached_data[FILE_NAME_SIMPLE_STREET_BUILDING_MAP]
    else:
        (street_nodes,
         street_edges,
         building_to_node) = create_simplified_street_network_data(plots_data, building_data, osm_nodes, osm_edges)

        write_cached_files({
            FILE_NAME_SIMPLE_STREET_NODES: street_nodes,
            FILE_NAME_SIMPLE_STREET_EDGES: street_edges,
            FILE_NAME_SIMPLE_STREET_BUILDING_MAP: building_to_node,
        })
        save_cache_hash(CACHE_NAME, new_hash, new_meta)

    return street_nodes, street_edges, building_to_node


if __name__ == "__main__":
    import time
    from app.processing.store.data_store import get_data_store, DataStore

    DEBUG_FLAG = True

    # prepare plot data s we can debug with a background map
    data_store: DataStore = get_data_store()
    data_store.load_all({"name": "Stadelhofen", "idents": ["0102"]})

    curr_plots_data: list[CleanPlotData] = get_data_store().clean_plot_data
    curr_building_data: list[CleanBuildingData] = get_data_store().clean_building_data
    curr_osm_nodes: list[OSMNode] = get_data_store().osm_nodes
    curr_osm_edges: list[OSMEdge] = get_data_store().osm_edges

    dev_invalidate_cache_from_meta_file(CACHE_NAME)

    start = time.time()
    street_nodes_new, street_edges_new, building_to_node_new = load_simplified_street_network_data(curr_plots_data,
                                                                                                   curr_building_data,
                                                                                                   curr_osm_nodes,
                                                                                                   curr_osm_edges)
    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
