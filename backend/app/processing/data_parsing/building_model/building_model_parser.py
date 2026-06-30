from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
from geopandas import GeoDataFrame
from pyproj import Transformer
from shapely import Point

from app.config.base_paths import RAW_DATA_PATH
from app.processing.caching.cache_helper import validate_cache, read_cached_files, \
    dev_invalidate_cache_from_meta_file, write_cached_files, save_cache_hash
from app.processing.data_parsing import LOCALIZED_CRS, ETRS89_CRS
from app.processing.data_parsing.building_model.building_model_parser_helper import iter_citygml_files_from_zips, \
    parse_citygml_root, convert_raw_building_data
from app.processing.data_parsing.building_model.building_model_types import RawBuilding3DModelData, \
    SurfaceBuilding3DModelData
from app.processing.data_parsing.building_model.gml_helper import make_tree, build_structure_tree, merge_trees, \
    print_tree
from app.processing.data_parsing.plots.plot_types import PlotData, BuildingData
from app.processing.store.geometry_helper import make_transformer

# Debug
DEBUG_FLAG: bool = False

# Raw Data file names
DIRECTORY_PREFIX = Path("building_model_data")
LOD2_ZIP_FILE_NAMES = ["LoD2_32_511_5276_2_bw.zip",
                       "LoD2_32_511_5278_2_bw.zip",
                       "LoD2_32_513_5276_2_bw.zip",
                       "LoD2_32_513_5278_2_bw.zip"]

# Cache file names
CACHE_NAME = "building_model_data"
FILE_NAME_BUILDING_MODELS = 'building_model_3d'


def parse_3d_model_data(
        boundary: GeoDataFrame,
        plots: list[PlotData],
        houses: list[BuildingData]
) -> list[SurfaceBuilding3DModelData]:
    zip_paths: list[Path] = [RAW_DATA_PATH / DIRECTORY_PREFIX / file_name for file_name in LOD2_ZIP_FILE_NAMES]

    transformer: Transformer = make_transformer(ETRS89_CRS, LOCALIZED_CRS)
    all_raw_buildings: list[RawBuilding3DModelData] = []

    global_tree = make_tree()

    for zip_path, gml_name, root in iter_citygml_files_from_zips(zip_paths):
        abs_tree = build_structure_tree(root)
        merge_trees(global_tree, abs_tree)

        parse_citygml_root(root, all_raw_buildings, boundary, transformer)

    all_buildings = convert_raw_building_data(all_raw_buildings, transformer)

    if DEBUG_FLAG:
        if False:
            print_tree(global_tree)
        print("plotting...     \n\n\nThis might take a while...")

        gdf_debug = gpd.GeoDataFrame(
            plots,
            geometry="geometry",
            crs=LOCALIZED_CRS
        )
        gdf_debug_2 = gpd.GeoDataFrame(
            houses,
            geometry="geometry",
            crs=LOCALIZED_CRS
        )

        rows_buildings = []
        rows_centroids = []

        for b in all_buildings:
            for idx, part in enumerate(b["building_geometry"]):
                # print(part["surfaces"])
                rows_buildings.append({
                    "building_id": str(b["id"]) + "_" + str(idx + 1),
                    "geometry": part["geometry"],
                })
                rows_centroids.append({
                    "building_id": str(b["id"]) + "_" + str(idx + 1),
                    "geometry": Point(part["anchor"][:2]),
                })

        gdf_ground = gpd.GeoDataFrame(rows_buildings, geometry="geometry", crs=LOCALIZED_CRS)
        gdf_centroids = gpd.GeoDataFrame(rows_centroids, geometry="geometry", crs=LOCALIZED_CRS)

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

        # Ground surfaces from CityGML
        gdf_ground.plot(
            ax=ax,
            color="none",
            edgecolor="red",
            linewidth=1.5
        )

        gdf_centroids.plot(
            ax=ax,
            color="blue",
            markersize=1
        )

        plt.show()

    return all_buildings


def load_3d_model_data(
        boundary: GeoDataFrame,
        plots: list[PlotData],
        houses: list[BuildingData]
) -> list[SurfaceBuilding3DModelData]:
    # collect file names for path resolution
    raw_file_names: list[Path] = [DIRECTORY_PREFIX / file_name for file_name in LOD2_ZIP_FILE_NAMES]
    cache_file_names: list[str] = [FILE_NAME_BUILDING_MODELS]

    # verify cache integrity and only load it when its valid
    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME, RAW_DATA_PATH, raw_file_names, cache_file_names)
    if is_valid:
        cached_data = read_cached_files(cache_file_names)

        building_models: list[SurfaceBuilding3DModelData] = cached_data[FILE_NAME_BUILDING_MODELS]
    else:
        building_models = parse_3d_model_data(boundary, plots, houses)

        # Store to cache
        write_cached_files({
            FILE_NAME_BUILDING_MODELS: building_models,
        })

        # only after storing the newly processed file do we set the cache flag file for future runs
        save_cache_hash(CACHE_NAME, new_hash, new_meta)

    return building_models


if __name__ == "__main__":
    import time
    from app.processing.store.data_store import DataStore, get_data_store

    DEBUG_FLAG = True

    # prepare plot data s we can debug with a background map
    data_store: DataStore = get_data_store()
    data_store.load_all()

    curr_boundary: GeoDataFrame = get_data_store().boundary
    curr_plots: list[PlotData] = data_store.plots_data
    curr_houses: list[BuildingData] = data_store.building_data

    dev_invalidate_cache_from_meta_file(CACHE_NAME)

    start = time.time()
    load_3d_model_data(curr_boundary, curr_plots, curr_houses)
    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
