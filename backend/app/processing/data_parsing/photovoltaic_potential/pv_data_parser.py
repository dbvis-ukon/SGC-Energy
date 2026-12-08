from pathlib import Path
from zipfile import ZipFile

import geopandas as gpd
from matplotlib import pyplot as plt

from app.config.base_paths import RAW_DATA_PATH
from app.processing.caching.cache_helper import validate_cache, save_cache_hash, read_cached_files, \
    write_cached_files, dev_invalidate_cache_from_meta_file
from app.processing.data_parsing.boundary.boundary_types import BoundaryData
from app.processing.data_parsing.photovoltaic_potential.pv_data_types import PvPotentialData, \
    SOLAR_POTENTIAL_GDF_KEY_MAPPING
from app.processing.geo_helper import ETRS89_CRS, LOCALIZED_CRS

# Debug
DEBUG_FLAG: bool = False

# Raw Data file names
DIRECTORY_PREFIX = Path("solar_potential_data")
# SOLAR_POTENTIAL_DATA_FILE = DIRECTORY_PREFIX / "8335_Solarpotenzial_Dachseiten_Konstanz.zip"

# Cache file names
CACHE_NAME = "pv_data"
FILE_NAME_SOLAR_POTENTIAL_DATA = "solar_potential"


def parse_pv_potential(zip_raw_path: Path, boundary: BoundaryData) -> list[PvPotentialData]:
    # loading 40 MB compressed...

    print(f"reading file...")
    zip_path = RAW_DATA_PATH / zip_raw_path

    with ZipFile(zip_path) as zf:
        shp_files = [n for n in zf.namelist() if n.lower().endswith(".shp")]

    if len(shp_files) != 1:
        raise ValueError(f"Expected exactly one .shp in {zip_path}, found {len(shp_files)}: {shp_files}")

    raw_roofs_gdf = gpd.read_file(f"zip://{zip_path.as_posix()}!{shp_files[0]}")

    print("converting...")
    raw_roofs_gdf = raw_roofs_gdf.set_crs(ETRS89_CRS)
    raw_roofs_gdf = raw_roofs_gdf.to_crs(LOCALIZED_CRS)
    roof_gdf = raw_roofs_gdf[raw_roofs_gdf.intersects(boundary["geometry"])]
    filtered_roofs = roof_gdf.drop(
        columns=[c for c in roof_gdf.columns if c not in SOLAR_POTENTIAL_GDF_KEY_MAPPING])
    filtered_roofs = filtered_roofs.rename(columns=SOLAR_POTENTIAL_GDF_KEY_MAPPING)

    # print(filtered_roofs.shape)
    # print(filtered_roofs.columns)
    # print(filtered_roofs.head())
    # for col in filtered_roofs.columns:
    #     if col == "geometry":
    #         continue
    #     print(col)
    #     uniques = sorted(filtered_roofs[col].unique())
    #     if isinstance(uniques[0], Number):
    #         print("min: " + str(min(uniques)), "max: " + str(max(uniques)), "avg: " + str(sum(uniques) / len(uniques)))
    #     else:
    #         print(uniques)

    pv_data: list[PvPotentialData] = []

    for index, row in enumerate(filtered_roofs.itertuples()):
        # print(row)
        new_data = PvPotentialData(
            id=index,
            roof_segment_id=row.roof_segment_id,
            common_building_id=row.common_building_id,
            geometry=row.geometry,

            # Specific Data
            roof_type=row.roof_type,
            roof_tilt_deg=row.roof_tilt_deg,
            roof_azimuth_deg=row.roof_azimuth_deg,

            roof_area_2d_m2=row.roof_area_2d_m2,
            roof_area_3d_m2=row.roof_area_3d_m2,

            pv_is_rack_mounted=row.pv_is_rack_mounted,
            pv_suitability_class=row.pv_suitability_class,
            solar_thermal_suitability_class=row.solar_thermal_suitability_class,

            usable_area_pv_flush_m2=row.usable_area_pv_flush_m2,
            usable_area_pv_racked_m2=row.usable_area_pv_racked_m2,
            usable_area_solar_thermal_m2=row.usable_area_solar_thermal_m2,

            irradiation_kwh_per_m2_per_year=row.irradiation_kwh_per_m2_per_year,
            shading_loss_flush_pct=row.shading_loss_flush_pct,
            shading_loss_racked_pct=row.shading_loss_racked_pct,

            relative_yield_flush_pct=row.relative_yield_flush_pct,
            relative_yield_racked_pct=row.relative_yield_racked_pct,
            energy_yield_per_kwp_flush_kwh_per_kwp_per_year=row.energy_yield_per_kwp_flush_kwh_per_kwp_per_year,
            energy_yield_per_kwp_racked_kwh_per_kwp_per_year=row.energy_yield_per_kwp_racked_kwh_per_kwp_per_year,
            energy_yield_total_flush_kwh_per_year=row.energy_yield_total_flush_kwh_per_year,
            energy_yield_total_racked_kwh_per_year=row.energy_yield_total_racked_kwh_per_year,

            installable_peak_power_kwp=row.installable_peak_power_kwp,
            energy_yield_chosen_kwh_per_year=row.energy_yield_chosen_kwh_per_year,
            module_count=row.module_count,
            co2_savings_kg_per_year=row.co2_savings_kg_per_year,
        )

        pv_data.append(new_data)

    if DEBUG_FLAG:
        fig, ax = plt.subplots(figsize=(20, 20))

        filtered_roofs.plot(
            ax=ax,
            color="yellow",
            edgecolor="black",
            alpha=0.5
        )

        plt.show()

    print("done!")

    return pv_data


def load_pv_potential(boundary: BoundaryData) -> list[PvPotentialData]:
    # collect file names for path resolution
    zip_raw_path: Path = sorted((RAW_DATA_PATH / DIRECTORY_PREFIX).glob("*.zip"))[0]
    if not zip_raw_path:
        raise FileNotFoundError(f"No .zip files found in {DIRECTORY_PREFIX}")
    raw_file_names: list[Path] = [p.relative_to(RAW_DATA_PATH) for p in [zip_raw_path]]

    cache_file_names: list[str] = [FILE_NAME_SOLAR_POTENTIAL_DATA]

    # verify cache integrity and only load it when its valid
    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME,
                                                  RAW_DATA_PATH,
                                                  raw_file_names,
                                                  cache_file_names,
                                                  input_params=boundary
                                                  )

    if is_valid:
        cached_data = read_cached_files(cache_file_names)

        curr_house_spec: list[PvPotentialData] = cached_data[FILE_NAME_SOLAR_POTENTIAL_DATA]
    else:
        curr_house_spec = parse_pv_potential(zip_raw_path, boundary)

        # Store to cache
        write_cached_files({
            FILE_NAME_SOLAR_POTENTIAL_DATA: curr_house_spec,
        })

        # only after storing the newly processed file do we set the cache flag file for future runs
        save_cache_hash(CACHE_NAME, new_hash, new_meta)

    # we return the actual spec data and the map so every node can access its specific ones later
    return curr_house_spec


if __name__ == "__main__":
    import time
    from app.processing.store.data_store import DataStore, get_data_store

    DEBUG_FLAG = True

    dev_invalidate_cache_from_meta_file(CACHE_NAME)

    # prepare building data for pre-check on ALKIS ids
    data_store: DataStore = get_data_store()
    data_store.load_all()

    curr_boundary: BoundaryData = data_store.boundary

    # for b in data_store.building_data:
    #     print(b["alkis_id"], b["raw_address"])
    #
    # for bm in data_store.building_models:
    #     print(bm["alkis_id"], bm["raw_address"])

    start = time.time()
    load_pv_potential(curr_boundary)
    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
