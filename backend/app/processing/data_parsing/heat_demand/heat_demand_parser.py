from pathlib import Path

import pandas as pd

from app.config.base_paths import RAW_DATA_PATH
from app.processing.caching.cache_helper import validate_cache, save_cache_hash, read_cached_files, \
    write_cached_files, dev_invalidate_cache_from_meta_file
from app.processing.data_parsing.heat_demand.heat_demand_helper import get_iwu_size, get_iwu_age, get_floor_approx
from app.processing.data_parsing.heat_demand.heat_demand_types import HeatDemandData, HEAT_DEMAND_CSV_KEY_MAPPING

# Debug
DEBUG_FLAG: bool = False

# Raw Data file names
DIRECTORY_PREFIX = Path("heat_demand_data")

# Cache file names
CACHE_NAME = "heat_demand_data"
FILE_NAME_HEAT_DEMAND_DATA = "heat_demand"


def parse_heat_demand(csv_path: Path) -> list[HeatDemandData]:
    df = pd.read_csv(RAW_DATA_PATH / csv_path,
                     encoding="latin-1",
                     sep=",",
                     decimal=",",
                     thousands=".",
                     skip_blank_lines=True,
                     skiprows=1,
                     usecols=list(HEAT_DEMAND_CSV_KEY_MAPPING)
                     )
    df = df.rename(columns=HEAT_DEMAND_CSV_KEY_MAPPING)

    # print(df.shape)
    # print(df.columns)
    # print(df.head())
    # print(df["gemod_building_type"].unique())
    # print(df["construction_period"].unique())

    heat_demand_data: list[HeatDemandData] = []

    for index, row in enumerate(df.itertuples()):
        # print(row)
        new_data = HeatDemandData(
            id=index,
            raw_alkis_id=row.raw_alkis_id,
            address_street=row.address_street,
            address_number=row.address_number,
            address_addendum=row.address_addendum,

            gemod_building_type=row.gemod_building_type,
            construction_period=row.construction_period,
            build_area=row.build_area,

            usable_floor_area=row.usable_floor_area,
            qh_kwh_a=row.qh_kwh_a,
            qw_kwh_a=row.qw_kwh_a,
            qoutg_kwh=row.qoutg_kwh,

            floors=get_floor_approx(row.usable_floor_area, row.build_area),
            iwu_size=get_iwu_size(row.gemod_building_type),
            iwu_age=get_iwu_age(row.construction_period),
        )

        # print(new_data)

        heat_demand_data.append(new_data)

    return heat_demand_data


def load_heat_demand() -> list[HeatDemandData]:
    # collect file names for path resolution
    csv_raw_path: Path = sorted((RAW_DATA_PATH / DIRECTORY_PREFIX).glob("*.csv"))[0]
    if not csv_raw_path:
        raise FileNotFoundError(f"No .csv files found in {DIRECTORY_PREFIX}")
    raw_file_names: list[Path] = [p.relative_to(RAW_DATA_PATH) for p in [csv_raw_path]]

    cache_file_names: list[str] = [FILE_NAME_HEAT_DEMAND_DATA]

    # verify cache integrity and only load it when its valid
    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME, RAW_DATA_PATH, raw_file_names, cache_file_names)
    if is_valid:
        cached_data = read_cached_files(cache_file_names)

        curr_house_spec: list[HeatDemandData] = cached_data[FILE_NAME_HEAT_DEMAND_DATA]
    else:
        curr_house_spec = parse_heat_demand(csv_raw_path)

        # Store to cache
        write_cached_files({
            FILE_NAME_HEAT_DEMAND_DATA: curr_house_spec,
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

    # for b in data_store.building_data:
    #     print(b["alkis_id"], b["raw_address"])

    # for bm in data_store.building_models:
    #     print(bm["alkis_id"], bm["raw_address"])

    start = time.time()
    load_heat_demand()
    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
