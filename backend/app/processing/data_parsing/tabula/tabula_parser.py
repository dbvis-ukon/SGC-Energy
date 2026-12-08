import string
from pathlib import Path

import pandas as pd

from app.config.base_paths import RAW_DATA_PATH
from app.processing.caching.cache_helper import validate_cache, save_cache_hash, read_cached_files, \
    write_cached_files, dev_invalidate_cache_from_meta_file
from app.processing.data_parsing.tabula.tabula_key_mapping import TABULA_XLSX_KEY_MAPPING
from app.processing.data_parsing.tabula.tabula_corrections import apply_tabula_corrections
from app.processing.data_parsing.tabula.tabula_layer_resistance import add_layer_resistances, \
    add_standard_measures
from app.processing.data_parsing.tabula.tabula_types import TabulaBuildingData

# Debug
DEBUG_FLAG: bool = False

# Raw Data file names
DIRECTORY_PREFIX = Path("tabula_data")
TABULA_DATA_FILE = DIRECTORY_PREFIX / "tabula-calculator.xlsx"

# Cache file names
CACHE_NAME = "tabula_data"
FILE_NAME_TABULA_DATA = "tabula_buildings"

# Constants for processing
SHEET_NAME = "Calc.Set.Building"
WANTED_COUNTRY = "DE"
WANTED_REGION = "N"
WANTED_DATA_TYPE = "ReEx"
BORDER_COLUMNS = (
    "construction_border_roof_1", "construction_border_roof_2",
    "construction_border_wall_1", "construction_border_wall_2", "construction_border_wall_3",
    "construction_border_floor_1", "construction_border_floor_2",
)
TEXT_CODE_COLUMNS = (
    *BORDER_COLUMNS,
    "code_roof_1", "code_roof_2",
    "code_wall_1", "code_wall_2", "code_wall_3",
    "code_floor_1", "code_floor_2",
    "attic_cond", "cellar_cond",
    "code_measure_roof_1", "code_measure_roof_2",
    "code_measure_wall_1", "code_measure_wall_2", "code_measure_wall_3",
    "code_measure_floor_1", "code_measure_floor_2",
    "code_measure_window_1", "code_measure_window_2", "code_measure_door_1",
    "measure_type_roof_1", "measure_type_roof_2",
    "measure_type_wall_1", "measure_type_wall_2", "measure_type_wall_3",
    "measure_type_floor_1", "measure_type_floor_2",
)


def get_iwu_age(construction_year_class_code: str) -> str:
    year_class_index = int(construction_year_class_code.split(".")[1])
    return string.ascii_uppercase[year_class_index - 1]


def parse_tabula() -> list[TabulaBuildingData]:
    df = pd.read_excel(RAW_DATA_PATH / TABULA_DATA_FILE,
                       sheet_name=SHEET_NAME,
                       usecols=lambda c: c in TABULA_XLSX_KEY_MAPPING,
                       )
    # missing optional columns are added as empty, so every record has the same keys
    df = df.reindex(columns=list(TABULA_XLSX_KEY_MAPPING)).rename(columns=TABULA_XLSX_KEY_MAPPING)

    region = df["building_variant_code"].str.split(".").str[1]
    df = df[(df["country_code"] == WANTED_COUNTRY) &
            (region == WANTED_REGION) &
            (df["data_type_code"] == WANTED_DATA_TYPE)]

    df = df.astype(object).where(df.notna(), None)

    if DEBUG_FLAG:
        print(df.shape)
        print(df[["building_variant_code", "building_variant_number", "iwu_size"]].head(20))

    tabula_data: list[TabulaBuildingData] = []

    for index, row in enumerate(df.to_dict("records")):
        # TABULA uses 0 instead of empty for missing construction codes
        for col in TEXT_CODE_COLUMNS:
            row[col] = row[col] if isinstance(row[col], str) else None
        for col in BORDER_COLUMNS:
            row[col] = row[col] and row[col].lower()
        new_data = TabulaBuildingData(
            id=index,
            iwu_age=get_iwu_age(row["construction_year_class_code"]),
            **row,
        )
        tabula_data.append(new_data)

    apply_tabula_corrections(tabula_data)
    add_layer_resistances(tabula_data)
    add_standard_measures(tabula_data)

    return tabula_data


def load_tabula() -> list[TabulaBuildingData]:
    # collect file names for path resolution
    raw_file_names: list[Path] = [TABULA_DATA_FILE, ]
    cache_file_names: list[str] = [FILE_NAME_TABULA_DATA]

    # verify cache integrity and only load it when its valid
    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME, RAW_DATA_PATH, raw_file_names, cache_file_names)
    if is_valid:
        cached_data = read_cached_files(cache_file_names)

        tabula_data: list[TabulaBuildingData] = cached_data[FILE_NAME_TABULA_DATA]
    else:
        tabula_data = parse_tabula()

        # Store to cache
        write_cached_files({
            FILE_NAME_TABULA_DATA: tabula_data,
        })

        # only after storing the newly processed file do we set the cache flag file for future runs
        save_cache_hash(CACHE_NAME, new_hash, new_meta)

    return tabula_data


if __name__ == "__main__":
    import time
    from pprint import pprint

    DEBUG_FLAG = True

    dev_invalidate_cache_from_meta_file(CACHE_NAME)

    start = time.time()
    curr_tabula_data = load_tabula()
    end = time.time()
    print(f"Loaded {len(curr_tabula_data)} TABULA buildings")
    if curr_tabula_data:
        pprint(curr_tabula_data[0], sort_dicts=False)
    print(f"Execution time: {end - start:.3f} seconds")
