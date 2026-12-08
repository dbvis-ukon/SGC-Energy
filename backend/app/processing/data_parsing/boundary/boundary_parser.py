import json
from pathlib import Path

import geopandas as gpd
import matplotlib.patheffects as pe
import shapely
from matplotlib import pyplot as plt

from app.config.base_paths import RAW_DATA_PATH
from app.local_logging import PRINT_ERR
from app.processing.caching.cache_helper import validate_cache, save_cache_hash, read_cached_files, \
    write_cached_files, dev_invalidate_cache_from_meta_file
from app.processing.data_parsing.boundary.boundary_helper import get_custom_boundary, get_quarter_data, get_boundary_gdf
from app.processing.data_parsing.boundary.boundary_types import BoundaryData, BaseBoundaryType
from app.processing.geo_helper import ETRS89_CRS, LOCALIZED_CRS

# Debug
DEBUG_FLAG: bool = False

# Raw Data file names
DIRECTORY_PREFIX = Path("boundary_data")

# DEBUG View
DISTRICT_BORDERS_FILE_NAME = DIRECTORY_PREFIX / "Verw-Grenzen_ALKIS.zip"

# Cache file names
CACHE_NAME = "boundary_data"
FILE_NAME_LOCALIZED_BOUNDARY = 'boundary'


def parse_boundary_data(geojson_path: Path, wanted_bounds: BaseBoundaryType | None) -> BoundaryData:
    new_boundary: BoundaryData

    # a wild walrus
    if wanted_bounds is not None and (idents := wanted_bounds["idents"]) is not None and len(idents) != 0:
        with open(f'{RAW_DATA_PATH / geojson_path}', 'r') as file:
            data = json.load(file)

        parsed_quarter_data = get_quarter_data(data)  # , DEBUG_FLAG)

        # validating input
        missing: set[str] = set(idents) - parsed_quarter_data.keys()
        if missing or len(missing) > 0:
            print(PRINT_ERR + f"ERROR: boundary_ids not found in parsed_quarter_data: {", ".join(missing)}")
            exit(1)

        print("merge geoms...")
        # merge the wanted polygons, this can create disconnected MultiPolygons
        geoms = [parsed_quarter_data[i]["geometry"] for i in idents]
        boundary_polygon = shapely.union_all(geoms)

        new_boundary = {
            "name": wanted_bounds["name"],
            "idents": wanted_bounds["idents"],
            "geometry": boundary_polygon,
        }

    else:
        print("loading custom...")
        boundary_polygon = get_custom_boundary()

        new_boundary = {
            "name": "custom_boundary",
            "idents": None,
            "geometry": boundary_polygon,
        }

    print("done!")

    # Debug view
    if DEBUG_FLAG:

        # Districts
        raw_districts_gdf = gpd.read_file(
            f'zip://{RAW_DATA_PATH / DISTRICT_BORDERS_FILE_NAME}!Verwaltungsgrenzen_NOrA_Jan_2026_ALKIS-Shape/v_al_gemeinde.shp')

        # print(raw_districts_gdf.crs)
        raw_districts_gdf = raw_districts_gdf.set_crs(ETRS89_CRS)
        districts_gdf = raw_districts_gdf.to_crs(LOCALIZED_CRS)

        # print(districts_gdf.columns)
        # print(districts_gdf["kreis_name"].unique())
        # print(districts_gdf["gemeinde_n"].unique())

        landkreis_gdf = districts_gdf[districts_gdf["kreis_name"] == "Konstanz"]

        curr_boundary_gdf = get_boundary_gdf(boundary_polygon)

        fig, ax = plt.subplots(figsize=(20, 20))

        curr_boundary_gdf.plot(
            ax=ax,
            color="red",
            edgecolor="black",
            alpha=0.5
        )

        landkreis_gdf.plot(
            ax=ax,
            color="green",
            edgecolor="white",
            alpha=0.3
        )

        label_cols = ["regierungs", "region_nam", "kreis_name", "gemeinde_n"]

        for _, row in landkreis_gdf.iterrows():
            pt = row.geometry.representative_point()  # always inside the polygon
            label = "\n".join(c + ": " + str(row[c]) for c in label_cols if row[c] is not None)
            ax.annotate(
                label,
                xy=(pt.x, pt.y),
                fontsize=5,
                ha="center",
                va="center",
                color="black",
                path_effects=[pe.withStroke(linewidth=2, foreground="white")],  # readable halo
            )

        ax.set_axis_off()
        # plt.savefig("map.pdf", bbox_inches="tight")  # zoomable, text stays sharp
        plt.show()

    return new_boundary


def load_boundary_data(wanted_bounds: BaseBoundaryType | None = None) -> BoundaryData:
    # collect file names for path resolution
    geojson_raw_path: Path = sorted((RAW_DATA_PATH / DIRECTORY_PREFIX).glob("*.geojson"))[0]
    if not geojson_raw_path:
        raise FileNotFoundError(f"No .geojson files found in {DIRECTORY_PREFIX}")
    raw_file_names: list[Path] = [p.relative_to(RAW_DATA_PATH) for p in [geojson_raw_path]]

    cache_file_names: list[str] = [FILE_NAME_LOCALIZED_BOUNDARY]

    # verify cache integrity and only load it when its valid
    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME,
                                                  RAW_DATA_PATH,
                                                  raw_file_names,
                                                  cache_file_names,
                                                  input_params=wanted_bounds
                                                  )
    if is_valid:
        cached_data = read_cached_files(cache_file_names)

        curr_boundary = cached_data[FILE_NAME_LOCALIZED_BOUNDARY]
    else:
        curr_boundary = parse_boundary_data(geojson_raw_path, wanted_bounds)

        # Store to cache
        write_cached_files({
            FILE_NAME_LOCALIZED_BOUNDARY: curr_boundary,
        })

        # only after storing the newly processed file do we set the cache flag file for future runs
        save_cache_hash(CACHE_NAME, new_hash, new_meta)

    return curr_boundary


if __name__ == "__main__":
    import time

    DEBUG_FLAG = True

    dev_invalidate_cache_from_meta_file(CACHE_NAME)

    start = time.time()
    load_boundary_data({"name": "Stadelhofen_wide", "idents": ["0101", "0102", "0103"]})
    end = time.time()

    print(f"Execution time: {end - start:.3f} seconds")
