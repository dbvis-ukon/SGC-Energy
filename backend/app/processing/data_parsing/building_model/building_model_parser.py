from pathlib import Path

import geopandas as gpd
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
from pyproj import Transformer

from app.config.base_paths import RAW_DATA_PATH
from app.local_logging import PRINT_ERR, PRINT_RESET
from app.processing.caching.cache_helper import validate_cache, read_cached_files, \
    dev_invalidate_cache_from_meta_file, write_cached_files, save_cache_hash
from app.processing.data_parsing.boundary.boundary_types import BoundaryData
from app.processing.data_parsing.building_model.building_model_helper import iter_citygml_files_from_zips, \
    convert_raw_building_data
from app.processing.data_parsing.building_model.building_model_types import RawBuilding3DModelData, \
    SurfaceBuilding3DModelData
from app.processing.data_parsing.building_model.gml_helper.gml_building_extraction import parse_citygml_root
from app.processing.data_parsing.building_model.gml_helper.gml_tree import make_tree, build_structure_tree, merge_trees
from app.processing.data_parsing.plots.plot_types import PlotData, BuildingData
from app.processing.geo_helper import ETRS89_CRS, LOCALIZED_CRS
from app.processing.geo_helper.geometry_helper import make_transformer

# Debug
DEBUG_FLAG: bool = False

# Raw Data file names
DIRECTORY_PREFIX = Path("building_model_data")

# Cache file names
CACHE_NAME = "building_model_data"
FILE_NAME_BUILDING_MODELS = 'building_model_3d'


def parse_3d_model_data(
        zip_paths: list[Path],
        boundary: BoundaryData,
        plots: list[PlotData],
        houses: list[BuildingData]
) -> list[SurfaceBuilding3DModelData]:
    transformer: Transformer = make_transformer(ETRS89_CRS, LOCALIZED_CRS)
    all_raw_buildings: list[RawBuilding3DModelData] = []

    global_tree = make_tree()

    print("reading GMLs...")
    for zip_path, gml_name, root in iter_citygml_files_from_zips(zip_paths):
        # print(zip_path, gml_name, root)
        abs_tree = build_structure_tree(root)
        merge_trees(global_tree, abs_tree)

        parse_citygml_root(root, all_raw_buildings, boundary)

    print("converting...")
    all_buildings: list[SurfaceBuilding3DModelData] = convert_raw_building_data(all_raw_buildings, transformer)

    print("done!")
    if DEBUG_FLAG:
        print("plotting...     \n\n\nThis might take a while...")

        gdf_debug_plots = gpd.GeoDataFrame(
            plots,
            geometry="geometry",
            crs=LOCALIZED_CRS
        )
        gdf_debug_houses = gpd.GeoDataFrame(
            houses,
            geometry="geometry",
            crs=LOCALIZED_CRS
        )

        rows_buildings = []

        for b in all_buildings:
            # print(part["surfaces"])
            if b["building_geometry"]["geometry"].geom_type != "Polygon":
                print(f"{PRINT_ERR} Invalid footprint found: {PRINT_RESET}")
                print(b)
            else:
                rows_buildings.append({
                    "building_id": str(b["id"]),
                    "geometry": b["building_geometry"]["geometry"],
                })

        gdf_ground = gpd.GeoDataFrame(rows_buildings, geometry="geometry", crs=LOCALIZED_CRS)

        fig, ax = plt.subplots(figsize=(20, 20))
        # Background
        gdf_debug_plots.plot(
            ax=ax,
            color="lightblue",
            edgecolor="gray",
            alpha=0.3
        )
        gdf_debug_houses.plot(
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

        for _, row in gdf_ground.iterrows():
            pt = row.geometry.representative_point()  # always inside the polygon
            label = row.building_id
            ax.annotate(
                label,
                xy=(pt.x, pt.y),
                fontsize=5,
                ha="center",
                va="center",
                color="black",
                path_effects=[pe.withStroke(linewidth=2, foreground="white")],  # readable halo
            )

        plt.show()

    return all_buildings


def load_3d_model_data(
        boundary: BoundaryData,
        plots: list[PlotData],
        houses: list[BuildingData]
) -> list[SurfaceBuilding3DModelData]:
    # collect file names for path resolution
    zip_paths: list[Path] = sorted((RAW_DATA_PATH / DIRECTORY_PREFIX).glob("*.zip"))
    if not zip_paths:
        raise FileNotFoundError(f"No .zip files found in {DIRECTORY_PREFIX}")
    raw_file_names: list[Path] = [p.relative_to(RAW_DATA_PATH) for p in zip_paths]
    cache_file_names: list[str] = [FILE_NAME_BUILDING_MODELS]

    # verify cache integrity and only load it when its valid
    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME,
                                                  RAW_DATA_PATH,
                                                  raw_file_names,
                                                  cache_file_names,
                                                  input_params=boundary
                                                  )
    if is_valid:
        cached_data = read_cached_files(cache_file_names)

        building_models: list[SurfaceBuilding3DModelData] = cached_data[FILE_NAME_BUILDING_MODELS]
    else:
        building_models = parse_3d_model_data(zip_paths, boundary, plots, houses)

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

    curr_boundary: BoundaryData = get_data_store().boundary
    curr_plots: list[PlotData] = data_store.plots_data
    curr_houses: list[BuildingData] = data_store.building_data

    dev_invalidate_cache_from_meta_file(CACHE_NAME)

    start = time.time()
    load_3d_model_data(curr_boundary, curr_plots, curr_houses)
    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
