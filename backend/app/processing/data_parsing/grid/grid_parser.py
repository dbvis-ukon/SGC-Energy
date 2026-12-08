from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
from shapely import LineString, Point

from app.config.base_paths import RAW_DATA_PATH
from app.data_models.base_data_types import Coord2D
from app.processing.caching.cache_helper import validate_cache, save_cache_hash, read_cached_files, \
    write_cached_files, dev_invalidate_cache_from_meta_file
from app.processing.data_matching.cleaned_building_types import CleanPlotData, CleanBuildingData
from app.processing.data_parsing.grid.grid_cable_helper import simplify_cable_types
from app.processing.data_parsing.grid.grid_geometry_categorization_helper import categorize_points, \
    categorize_lines
from app.processing.data_parsing.grid.grid_graph_helper import create_fully_connected_graph
from app.processing.data_parsing.grid.grid_parser_helper import read_all_grid_network_tables
from app.processing.data_parsing.grid.grid_types.graph_types import GridEdge, GridNode, \
    CableType
from app.processing.data_parsing.grid.grid_types.grid_config import LV_TRANSFORMER_KEY, LV_DISTRIBUTION_KEY, \
    LV_CONSUMER_KEY, \
    LV_CONNECTION_KEY, \
    LV_JUNCTION_KEY, LV_END_KEY
from app.processing.geo_helper import LOCALIZED_CRS

# Debug
DEBUG_FLAG: bool = False

# Raw Data file names
DIRECTORY_PREFIX = Path("power_grid_data")
FIRST_GRID_SECTOR_NAME = DIRECTORY_PREFIX / "A8.dgs"
SECOND_GRID_SECTOR_NAME = DIRECTORY_PREFIX / "A45.dgs"

# Cache file names
CACHE_NAME = "grid_data"
FILE_NAME_LOCAL_GRID_NODES = 'grid_nodes'
FILE_NAME_LOCAL_GRID_EDGES = 'grid_edges'
FILE_NAME_LOCAL_GRID_CABLE_TYPES = 'grid_cable_types'

# Constants for processing
LV_LINE_HOUSE_PREFIX = "NSHA"


def parse_grid_data(
        plots: list[CleanPlotData],
        houses: list[CleanBuildingData]
) -> tuple[list[GridNode], list[GridEdge], list[CableType]]:
    all_points_gdf, all_lines_gdf, all_cable_types_df = read_all_grid_network_tables(
        [FIRST_GRID_SECTOR_NAME, SECOND_GRID_SECTOR_NAME]
    )

    # Read all provided points (not final more will be added when looking at edges)
    all_points, provider_ids, consumer_ids, coord_to_node_id = categorize_points(all_points_gdf,
                                                                                 LV_TRANSFORMER_KEY,
                                                                                 LV_DISTRIBUTION_KEY,
                                                                                 LV_CONSUMER_KEY)

    all_cable_types, cable_translation_map = simplify_cable_types(all_cable_types_df)

    # Read in all lines and treat all their coordinates as new nodes, so it's consistent with before.
    all_points, all_path_segments, all_edges, node_pair_to_edge_map = categorize_lines(all_lines_gdf,
                                                                                       provider_ids,
                                                                                       consumer_ids,
                                                                                       LV_CONNECTION_KEY,
                                                                                       cable_translation_map,
                                                                                       all_points,
                                                                                       coord_to_node_id)

    # create an abstraction layer by matching endpoints and adding missing connections in between.
    all_points, all_edges = create_fully_connected_graph(all_points,
                                                         coord_to_node_id,
                                                         provider_ids,
                                                         consumer_ids,
                                                         all_path_segments,
                                                         all_edges,
                                                         node_pair_to_edge_map,
                                                         LV_CONNECTION_KEY,
                                                         LV_JUNCTION_KEY,
                                                         LV_END_KEY)

    if DEBUG_FLAG:
        print("plotting...     \n\n\nThis might take a while...")

        gdf_debug = gpd.GeoDataFrame(
            plots,
            geometry="model",
            crs=LOCALIZED_CRS
        )
        gdf_debug_2 = gpd.GeoDataFrame(
            houses,
            geometry=[house["model"]["geometry"] for house in houses],
            crs=LOCALIZED_CRS
        )

        # prepare nodes and edges as gdf
        node_gdf = gpd.GeoDataFrame(
            all_points.values(),
            geometry=[Point(xy) for xy in [node["coord"] for node in all_points.values()]],
            crs=LOCALIZED_CRS,
        )

        # prepare edges as gdf:
        edge_data = []

        for row in all_edges:
            new_edge_to_plot = {}
            coords: list[Coord2D] = [all_points[a]["coord"] for a in row["node_ids"]]
            new_edge_to_plot["geometry"] = LineString(coords)
            # new_edge_to_plot["cable_type"] = row["cable_type"]
            edge_data.append(new_edge_to_plot)

        edge_gdf = gpd.GeoDataFrame(edge_data, geometry="geometry", crs=LOCALIZED_CRS)

        fig, ax = plt.subplots(figsize=(20, 20))
        # Background
        gdf_debug.plot(
            ax=ax,
            color="lightblue",
            edgecolor="gray",
            alpha=0.3
        )
        gdf_debug_2.plot(
            ax=ax,
            color="green",
            edgecolor="lightgreen",
            alpha=0.3
        )

        # highlight important nodes
        node_gdf.plot(
            ax=ax,
            color='red',
            edgecolor='gray',
            alpha=0.8,
            markersize=50
        )

        edge_gdf.plot(
            ax=ax,
            color='blue',
            edgecolor='gray',
            alpha=0.8
        )

        plt.show()

    return list(all_points.values()), all_edges, all_cable_types


def load_grid(plots: list[CleanPlotData], houses: list[CleanBuildingData]) -> tuple[
    list[GridNode], list[GridEdge], list[CableType]]:
    # collect file names for path resolution
    raw_file_names: list[Path] = [FIRST_GRID_SECTOR_NAME, SECOND_GRID_SECTOR_NAME]
    cache_file_names: list[str] = [FILE_NAME_LOCAL_GRID_NODES,
                                   FILE_NAME_LOCAL_GRID_EDGES,
                                   FILE_NAME_LOCAL_GRID_CABLE_TYPES]

    # verify cache integrity and only load it when its valid
    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME, RAW_DATA_PATH, raw_file_names, cache_file_names)
    if is_valid:
        cached_data = read_cached_files(cache_file_names)

        grid_nodes: list[GridNode] = cached_data[FILE_NAME_LOCAL_GRID_NODES]
        grid_edges: list[GridEdge] = cached_data[FILE_NAME_LOCAL_GRID_EDGES]
        grid_cable_types: list[CableType] = cached_data[FILE_NAME_LOCAL_GRID_CABLE_TYPES]

    else:
        grid_nodes, grid_edges, grid_cable_types = parse_grid_data(plots, houses)

        # Store to cache
        write_cached_files({
            FILE_NAME_LOCAL_GRID_NODES: grid_nodes,
            FILE_NAME_LOCAL_GRID_EDGES: grid_edges,
            FILE_NAME_LOCAL_GRID_CABLE_TYPES: grid_cable_types,
        })

        # only after storing the newly processed file do we set the cache flag file for future runs
        save_cache_hash(CACHE_NAME, new_hash, new_meta)

    return grid_nodes, grid_edges, grid_cable_types


if __name__ == "__main__":
    import time
    from app.processing.store.data_store import get_data_store, DataStore

    DEBUG_FLAG = True

    # prepare plot data s we can debug with a background map
    data_store: DataStore = get_data_store()
    data_store.load_all()
    curr_plots: list[CleanPlotData] = data_store.clean_plot_data
    curr_houses: list[CleanBuildingData] = data_store.clean_building_data

    # dev_invalidate_cache_from_raw_file(RAW_DATA_PATH, first_grid_sector_name)
    dev_invalidate_cache_from_meta_file(CACHE_NAME)

    start = time.time()
    load_grid(curr_plots, curr_houses)
    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
