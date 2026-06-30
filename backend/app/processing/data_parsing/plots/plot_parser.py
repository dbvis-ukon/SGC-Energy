from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
from geopandas.geodataframe import GeoDataFrame

from app.config.base_paths import RAW_DATA_PATH
from app.processing.caching.cache_helper import validate_cache, read_cached_files, \
    dev_invalidate_cache_from_raw_file, write_cached_files, save_cache_hash
from app.processing.data_parsing.geo_projections_config import LOCALIZED_CRS
from app.processing.data_parsing.plots.plot_parser_helper import verify_plot_data, filter_plot_data
from app.processing.data_parsing.plots.plot_types import PlotData, BuildingData, DistrictAreaUse

# Debug
DEBUG_FLAG: bool = False

# Raw Data file names
DIRECTORY_PREFIX = Path("plot_data")
ALKIS_ZIP_FILE_NAME = DIRECTORY_PREFIX / "ALKIS-oE_086660_Konstanz_shp.zip"

# Cache file names
CACHE_NAME = "plot_data"
FILE_NAME_LOCALIZED_PLOTS = 'plot_plots'
FILE_NAME_LOCALIZED_BUILDINGS = 'plot_buildings'
FILE_NAME_LOCALIZED_DISTRICT_USE = 'plot_area_use'

# Constants for processing
NECESSARY_SHAPE_FILES = {"area_use": 'nutzung', "plots": 'flurstueck',
                         "plot_use": 'nutzungFlurstueck', "buildings": 'gebaeudeBauwerke', }
WANTED_BUILD_TYPES = ['Wohn- und Geschäftsgebäude', 'Wohnhaus', 'Wohn- und Bürogebäude', 'Wohn- und Betriebsgebäude',
                      'Wohn- und Verwaltungsgebäude', 'Betriebsgebäude', 'Gaststätte, Restaurant', 'Geschäftsgebäude',
                      'Bürogebäude', 'Hotel, Motel, Pension', 'Kiosk', 'Verwaltungsgebäude', 'Gemeindehaus',
                      'Allgemein bildende Schule', 'Seniorenheim', 'Kinderkrippe, Kindergarten, Kindertagesstätte']


def extract_and_filter_shapes_from_zip(local_boundary: gpd.GeoDataFrame) -> dict[str, gpd.GeoDataFrame]:
    verify_plot_data(ALKIS_ZIP_FILE_NAME, NECESSARY_SHAPE_FILES)

    local_contained_gdfs = {}

    for logical_name, shape_name in NECESSARY_SHAPE_FILES.items():
        shp_path = f"zip://{RAW_DATA_PATH / ALKIS_ZIP_FILE_NAME}!{shape_name}.shp"
        full_gdf = gpd.read_file(shp_path).to_crs(LOCALIZED_CRS)  # read and project
        filtered = full_gdf[full_gdf.intersects(local_boundary.union_all())]
        local_contained_gdfs[logical_name] = filtered

    print("Shape files loaded!")
    return local_contained_gdfs


def parse_plots(boundary: gpd.GeoDataFrame) -> tuple[
    list[DistrictAreaUse],
    list[PlotData],
    list[BuildingData],
]:
    # retrieve boundary and load the contained data
    curr_data = extract_and_filter_shapes_from_zip(boundary)
    area_use, plots, plot_use, buildings = [curr_data[k] for k in NECESSARY_SHAPE_FILES.keys()]

    (district_area_use,
     plots_data,
     building_data,) = filter_plot_data(area_use,
                                        plots,
                                        plot_use,
                                        buildings,
                                        WANTED_BUILD_TYPES)

    # Debug view
    if DEBUG_FLAG:
        gdf_debug = gpd.GeoDataFrame(
            district_area_use.values(),
            geometry="geometry",
            crs=LOCALIZED_CRS
        )

        gdf_debug_1 = gpd.GeoDataFrame(
            plots_data.values(),
            geometry="geometry",
            crs=LOCALIZED_CRS
        )
        gdf_debug_2 = gpd.GeoDataFrame(
            building_data.values(),
            geometry="geometry",
            crs=LOCALIZED_CRS
        )

        fig, ax = plt.subplots(figsize=(20, 20))
        # gdf_debug.plot(
        #     ax=ax,
        #     color="red",
        #     edgecolor="red",
        #     alpha=0.3
        # )
        gdf_debug_1.plot(
            ax=ax,
            color="green",
            edgecolor="lightgreen",
            alpha=0.3
        )
        gdf_debug_2.plot(
            ax=ax,
            color="lightblue",
            edgecolor="gray",
            alpha=0.3
        )
        plt.show()

    return list(district_area_use.values()), list(plots_data.values()), list(building_data.values())


def load_plots(boundary: gpd.GeoDataFrame) -> tuple[
    list[DistrictAreaUse],
    list[PlotData],
    list[BuildingData],
]:
    # collect file names for path resolution
    raw_file_names: list[Path] = [ALKIS_ZIP_FILE_NAME]
    cache_file_names: list[str] = [
        FILE_NAME_LOCALIZED_PLOTS,
        FILE_NAME_LOCALIZED_BUILDINGS,
        FILE_NAME_LOCALIZED_DISTRICT_USE,
    ]

    # verify cache integrity and only load it when its valid
    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME, RAW_DATA_PATH, raw_file_names, cache_file_names)
    if is_valid:
        cached_data = read_cached_files(cache_file_names)

        district_area_use: list[DistrictAreaUse] = cached_data[FILE_NAME_LOCALIZED_DISTRICT_USE]
        plots_data: list[PlotData] = cached_data[FILE_NAME_LOCALIZED_PLOTS]
        building_data: list[BuildingData] = cached_data[FILE_NAME_LOCALIZED_BUILDINGS]

    else:
        (district_area_use,
         plots_data,
         building_data,) = parse_plots(boundary)

        # Store to cache
        write_cached_files({
            FILE_NAME_LOCALIZED_DISTRICT_USE: district_area_use,
            FILE_NAME_LOCALIZED_PLOTS: plots_data,
            FILE_NAME_LOCALIZED_BUILDINGS: building_data,
        })

        # only after storing the newly processed file do we set the cache flag file for future runs
        save_cache_hash(CACHE_NAME, new_hash, new_meta)

    return district_area_use, plots_data, building_data


if __name__ == "__main__":
    import time
    from app.processing.store.data_store import get_data_store

    DEBUG_FLAG = True

    # prepare plot data s we can debug with a background map
    get_data_store().load_all()
    curr_boundary: GeoDataFrame = get_data_store().boundary

    dev_invalidate_cache_from_raw_file(RAW_DATA_PATH, ALKIS_ZIP_FILE_NAME)
    # dev_invalidate_cache_from_meta_file(CACHE_NAME)

    start = time.time()
    load_plots(curr_boundary)
    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
