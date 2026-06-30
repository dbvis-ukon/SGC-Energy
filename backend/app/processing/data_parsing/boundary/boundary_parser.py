from pathlib import Path

import geopandas as gpd
from shapely import Polygon
from shapely.geometry.base import BaseGeometry

from app.config.base_paths import RAW_DATA_PATH
from app.processing.caching.cache_helper import validate_cache, save_cache_hash, read_cached_files, \
    write_cached_files, dev_invalidate_cache_from_raw_file
from app.processing.data_parsing.boundary.manual_boundary import MANUAL_COORDS
from app.processing.data_parsing.geo_projections_config import LOCALIZED_CRS, WGS84_CRS

# Debug
DEBUG_FLAG: bool = False

# Raw Data file names
DIRECTORY_PREFIX = Path("boundary_data")
ZIPCODE_SECTORS_ZIP_FILE_NAME = DIRECTORY_PREFIX / "Kleinräumige_Gliederung_-5522761317040177735.zip"
ZIPCODE_QUARTERS_ZIP_FILE_NAME = DIRECTORY_PREFIX / "Kleinräumige_Gliederung_8477951390856190765.zip"

# Cache file names
CACHE_NAME = "boundary_data"
FILE_NAME_LOCALIZED_BOUNDARY = 'boundary'

# Constants for processing
LOCALIZED_SECTOR_FIELD = "STT_NR"
LOCALIZED_SECTOR_KEY = ["010"]

LOCALIZED_QUARTER_FIELD = "STV_NR"
LOCALIZED_QUARTER_KEYS = [101_000, 102_000, 103_000]


def parse_manual_boundary(coordinates: list[list[float]]) -> gpd.GeoDataFrame:
    # coordinates is your [[lng, lat], [lng, lat], ...] array from deckgl
    polygon = Polygon(coordinates)

    gdf = gpd.GeoDataFrame({'geometry': [polygon]}, crs=WGS84_CRS)
    gdf = gdf.to_crs(LOCALIZED_CRS)

    return gdf


def parse_boundary_data(use_sector: bool, use_manual: bool) -> gpd.GeoDataFrame:
    if use_manual:
        gdf_result = parse_manual_boundary(MANUAL_COORDS)
    else:
        if use_sector:
            gdf = gpd.read_file(f'zip://{RAW_DATA_PATH / ZIPCODE_SECTORS_ZIP_FILE_NAME}!Stadtteilfläche.shp')
            filtered = gdf[gdf[LOCALIZED_SECTOR_FIELD].isin(LOCALIZED_SECTOR_KEY)]
        else:
            gdf = gpd.read_file(f'zip://{RAW_DATA_PATH / ZIPCODE_QUARTERS_ZIP_FILE_NAME}!Stadviertelfläche.shp')
            filtered = gdf[gdf[LOCALIZED_QUARTER_FIELD].isin(LOCALIZED_QUARTER_KEYS)]

        filtered = filtered.to_crs(LOCALIZED_CRS)
        geom_union: BaseGeometry = filtered.union_all()  # create one Multi-/Polygon shape

        gdf_result = gpd.GeoDataFrame({'geometry': [geom_union]}, crs=LOCALIZED_CRS)
        # this should have only one row!

    return gdf_result


def load_boundary_data() -> gpd.GeoDataFrame:
    # collect file names for path resolution
    raw_file_names: list[Path] = [ZIPCODE_SECTORS_ZIP_FILE_NAME, ZIPCODE_QUARTERS_ZIP_FILE_NAME, ]
    cache_file_names: list[str] = [FILE_NAME_LOCALIZED_BOUNDARY]

    # verify cache integrity and only load it when its valid
    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME, RAW_DATA_PATH, raw_file_names, cache_file_names)
    if is_valid:
        cached_data = read_cached_files(cache_file_names)

        curr_boundary = cached_data[FILE_NAME_LOCALIZED_BOUNDARY]
    else:
        curr_boundary = parse_boundary_data(use_sector=False, use_manual=True)

        # Store to cache
        write_cached_files({
            FILE_NAME_LOCALIZED_BOUNDARY: curr_boundary,
        })

        # only after storing the newly processed file do we set the cache flag file for future runs
        save_cache_hash(CACHE_NAME, new_hash, new_meta)

    return curr_boundary  # we only return streets as the houses and other_buildings get matched to the existing data


if __name__ == "__main__":
    import time

    DEBUG_FLAG = True

    dev_invalidate_cache_from_raw_file(RAW_DATA_PATH, ZIPCODE_SECTORS_ZIP_FILE_NAME)
    # dev_invalidate_cache_from_meta_file(CACHE_NAME)

    start = time.time()
    load_boundary_data()
    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
