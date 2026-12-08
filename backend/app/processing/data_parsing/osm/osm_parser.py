import xml.etree.ElementTree as XmlElemTree
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
from shapely import LineString, Point

from app.config.base_paths import RAW_DATA_PATH, CACHE_PATH
from app.processing.caching.cache_helper import validate_cache, save_cache_hash, read_cached_files, \
    write_cached_files, dev_invalidate_cache_from_meta_file
from app.processing.data_matching.cleaned_building_types import CleanPlotData, CleanBuildingData
from app.processing.data_parsing.boundary.boundary_types import BoundaryData
from app.processing.data_parsing.osm.osm_graph_types import OSMNode, OSMEdge
from app.processing.data_parsing.osm.osm_parser_helper import extract_streets, extract_point_coords
from app.processing.geo_helper import LOCALIZED_CRS

# Debug
DEBUG_FLAG: bool = False

# Raw Data file names
DIRECTORY_PREFIX = Path("osm_data")

# Cache file names
CACHE_NAME = "osm_data"
FILEPATH_LOCALIZED_OSM_NODES = CACHE_PATH / 'osm_nodes'
FILEPATH_LOCALIZED_OSM_EDGES = CACHE_PATH / 'osm_edges'

# Constants for processing
WANTED_STREET_TYPES = {
    "motorway", "trunk", "primary", "secondary", "tertiary",
    "residential", "unclassified", "living_street", "service", "pedestrian", "footway", "cycleway", "track", "path"
}


def parse_osm_data(
        osm_raw_path: Path,
        local_boundary: BoundaryData,
        plots_data: list[CleanPlotData],
        building_data: list[CleanBuildingData],
) -> tuple[list[OSMNode], list[OSMEdge]]:
    # set up XML parsing tree
    tree = XmlElemTree.parse(RAW_DATA_PATH / osm_raw_path)
    root: XmlElemTree.Element = tree.getroot()

    print("extract points and streets...")

    # extract nodes
    osm_nodes, osm_id_to_node_id_map = extract_point_coords(root, local_boundary)

    # extract edges
    osm_nodes, street_segments = extract_streets(root, osm_nodes, osm_id_to_node_id_map, WANTED_STREET_TYPES)

    print("done!")

    # Debug view
    if DEBUG_FLAG:
        print("plotting...     \n\n\nThis might take a while...")

        # prepare nodes and edges as gdf
        nodes_gdf = gpd.GeoDataFrame(
            osm_nodes.values(),
            geometry=[Point(xy) for xy in [node["coord"] for node in osm_nodes.values()]],
            crs=LOCALIZED_CRS,
        )

        # prepare street edges as gdf:
        edge_data = []

        for row in street_segments:
            coords = [osm_nodes[a]["coord"] for a in row["node_ids"]]

            edge_data.append({
                "geometry": LineString(coords),
                "type": row["type"],
                "edge_id": row["edge_id"]  # optional but useful
            })

        streets_gdf = gpd.GeoDataFrame(
            edge_data,
            geometry="geometry",
            crs=LOCALIZED_CRS
        )

        fig, ax = plt.subplots(figsize=(20, 20))

        streets_gdf.plot(
            ax=ax,
            column="type",
            categorical=True,
            legend=True,
            linewidth=1.5
        )

        nodes_gdf[nodes_gdf["is_junction"]].plot(
            ax=ax,
            color='red',
            alpha=0.5,
            markersize=30
        )

        plt.show()

    return list(osm_nodes.values()), street_segments


def load_osm_data(
        boundary: BoundaryData,
        plots_data: list[CleanPlotData],
        building_data: list[CleanBuildingData]
):
    # collect file names for path resolution
    osm_raw_path: Path = sorted((RAW_DATA_PATH / DIRECTORY_PREFIX).glob("*.osm"))[0]
    if not osm_raw_path:
        raise FileNotFoundError(f"No .zip files found in {DIRECTORY_PREFIX}")
    raw_file_names: list[Path] = [p.relative_to(RAW_DATA_PATH) for p in [osm_raw_path]]

    # requires the data from the plots, as these are our ground truth
    cache_file_names: list[str] = [
        FILEPATH_LOCALIZED_OSM_NODES,
        FILEPATH_LOCALIZED_OSM_EDGES,
    ]

    # verify cache integrity and only load it when its valid
    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME,
                                                  RAW_DATA_PATH,
                                                  raw_file_names,
                                                  cache_file_names,
                                                  input_params=boundary
                                                  )
    if is_valid:
        cached_data = read_cached_files(cache_file_names)

        osm_nodes = cached_data[FILEPATH_LOCALIZED_OSM_NODES]
        osm_edges = cached_data[FILEPATH_LOCALIZED_OSM_EDGES]
    else:
        osm_nodes, osm_edges = parse_osm_data(osm_raw_path, boundary, plots_data, building_data)

        # Store to cache
        write_cached_files({
            FILEPATH_LOCALIZED_OSM_NODES: osm_nodes,
            FILEPATH_LOCALIZED_OSM_EDGES: osm_edges,
        })

        # only after storing the newly processed file do we set the cache flag file for future runs
        save_cache_hash(CACHE_NAME, new_hash, new_meta)

    return osm_nodes, osm_edges  # houses and other_buildings get matched to the existing data


if __name__ == "__main__":
    import time
    from app.processing.store.data_store import get_data_store

    DEBUG_FLAG = True

    # prepare plot data s we can debug with a background map
    get_data_store().load_all()
    curr_boundary = get_data_store().boundary
    curr_plots = get_data_store().clean_plot_data
    curr_houses = get_data_store().clean_building_data

    # dev_invalidate_cache_from_raw_file(RAW_DATA_PATH, OSM_FILE_NAME)
    dev_invalidate_cache_from_meta_file(CACHE_NAME)

    start = time.time()
    load_osm_data(curr_boundary, curr_plots, curr_houses)
    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
