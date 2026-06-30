from pathlib import Path

import geopandas as gpd
from matplotlib import pyplot as plt

from app.config.base_paths import CACHE_PATH
from app.processing.caching.cache_helper import validate_cache, read_cached_files, write_cached_files, save_cache_hash, \
    dev_invalidate_cache_from_meta_file
from app.processing.data_matching.plots.cleaned_building_types import CleanBuildingData, CleanPlotData
from app.processing.data_matching.plots.plot_matching_helper import match_data
from app.processing.data_parsing import LOCALIZED_CRS
from app.processing.data_parsing.building_model.building_model_parser import FILE_NAME_BUILDING_MODELS
from app.processing.data_parsing.building_model.building_model_types import SurfaceBuilding3DModelData
from app.processing.data_parsing.house_spec.house_spec_parser import FILE_NAME_HOUSE_SPEC_DATA
from app.processing.data_parsing.house_spec.house_spec_types import HouseSpecType
from app.processing.data_parsing.plots.plot_parser import FILE_NAME_LOCALIZED_PLOTS
from app.processing.data_parsing.plots.plot_types import PlotData, BuildingData

# Debug
DEBUG_FLAG: bool = False

CACHE_NAME = "matched_plot_data"
FILE_NAME_CLEAN_PLOTS = 'clean_plots'
FILE_NAME_CLEAN_BUILDINGS = 'clean_buildings'


def create_plot_matched_data(
        plots_data: list[PlotData],
        building_data: list[BuildingData],
        building_models: list[SurfaceBuilding3DModelData],
        house_spec_data: list[HouseSpecType],
) -> tuple[list[CleanPlotData], list[CleanBuildingData]]:
    clean_plot_data, clean_building_lookup = match_data(plots_data,
                                                        building_data,
                                                        building_models,
                                                        house_spec_data)

    # Debug view
    if DEBUG_FLAG:
        gdf_debug_plots = gpd.GeoDataFrame(
            plots_data,
            geometry="geometry",
            crs=LOCALIZED_CRS
        )

        fig, ax = plt.subplots(figsize=(20, 20))

        gdf_debug_plots.plot(
            ax=ax,
            color="green",
            edgecolor="lightgreen",
            alpha=0.1
        )

        plt.show()

    return clean_plot_data, clean_building_lookup


def load_plot_matched_data(
        plots_data: list[PlotData],
        building_data: list[BuildingData],
        building_models: list[SurfaceBuilding3DModelData],
        house_spec_data: list[HouseSpecType],
) -> tuple[list[CleanPlotData], list[CleanBuildingData]]:
    # As this is not from a raw datasource, we set the input to the cached files from the plots, BUT we don't read them.
    # We use them to verify our cache, the data simply comes from the data store at this point in time.
    raw_file_names: list[Path] = []
    raw_file_idents = [FILE_NAME_LOCALIZED_PLOTS, FILE_NAME_BUILDING_MODELS, FILE_NAME_HOUSE_SPEC_DATA]
    raw_data_path = CACHE_PATH

    # extensions in order of preference
    file_extensions = [".json", ".json.gz", ".csv", ".parquet"]

    for name in raw_file_idents:
        for ext in file_extensions:
            candidate = CACHE_PATH / f"{name}{ext}"
            if candidate.exists():
                raw_file_names.append(candidate)
                break
        else:
            raise FileNotFoundError(f"No cached file found for '{name}'")

    cache_file_names: list[str] = [FILE_NAME_CLEAN_PLOTS, FILE_NAME_CLEAN_BUILDINGS]

    # verify cache integrity and only load it when it's valid!
    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME, raw_data_path, raw_file_names, cache_file_names)
    if is_valid:
        cached_data = read_cached_files(cache_file_names)

        clean_plots = cached_data[FILE_NAME_CLEAN_PLOTS]
        clean_buildings = cached_data[FILE_NAME_CLEAN_BUILDINGS]
    else:
        clean_plots, clean_buildings = create_plot_matched_data(plots_data, building_data, building_models,
                                                                house_spec_data)

        # Store to cache
        write_cached_files({
            FILE_NAME_CLEAN_PLOTS: clean_plots,
            FILE_NAME_CLEAN_BUILDINGS: clean_buildings
        })

        # only after storing the newly processed file do we set the cache flag file for future runs
        save_cache_hash(CACHE_NAME, new_hash, new_meta)

    return clean_plots, clean_buildings


if __name__ == "__main__":
    import time
    from app.processing.store.data_store import get_data_store, DataStore

    DEBUG_FLAG = True

    # prepare plot data s we can debug with a background map
    data_store: DataStore = get_data_store()
    data_store.load_all()

    curr_plots_data: list[PlotData] = get_data_store().plots_data
    curr_building_data: list[BuildingData] = get_data_store().building_data
    curr_building_models: list[SurfaceBuilding3DModelData] = get_data_store().building_models
    curr_house_spec_data: list[HouseSpecType] = get_data_store().house_specs

    dev_invalidate_cache_from_meta_file(CACHE_NAME)

    start = time.time()
    load_plot_matched_data(curr_plots_data, curr_building_data, curr_building_models, curr_house_spec_data)
    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
