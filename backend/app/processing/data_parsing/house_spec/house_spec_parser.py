from pathlib import Path

from openpyxl import load_workbook

from app.config.base_paths import RAW_DATA_PATH
from app.processing.caching.cache_helper import validate_cache, save_cache_hash, read_cached_files, \
    write_cached_files, dev_invalidate_cache_from_meta_file
from app.processing.data_parsing.house_spec.house_spec_types import ENP_TO_HOUSE_SPEC_KEY_MAP, HouseSpecId_int, \
    HouseSpecType

# Debug
DEBUG_FLAG: bool = False

# Raw Data file names
DIRECTORY_PREFIX = Path("enp_data")
ENP_DATA_FILE = DIRECTORY_PREFIX / "Daten_ENP_2023_Stadelhofen.xlsx"

# Cache file names
CACHE_NAME = "house_spec_data"
FILE_NAME_HOUSE_SPEC_DATA = 'house_spec'


def get_comparable_address(address_dict) -> str:
    clean_name = address_dict['address_street'].strip().lower()
    cleaned_addendum = str(address_dict['address_addendum']) if address_dict['address_addendum'] else ''
    return (clean_name + '_' + str(address_dict['address_number']) + cleaned_addendum).strip().lower()


def parse_enp_data() -> list[HouseSpecType]:
    import warnings

    # Suppress specific warning that the custom header and footers cannot be read, but we don't use them anyway
    warnings.filterwarnings(
        "ignore",
        message="Cannot parse header or footer",
        category=UserWarning,
        module="openpyxl"
    )

    # load workbook in read-only mode (efficient for big files)
    curr_workbook = load_workbook(filename=RAW_DATA_PATH / ENP_DATA_FILE, read_only=True)
    curr_worksheet = curr_workbook.active  # first (and only) sheet

    # extract headers once
    headers = [cell for cell in next(curr_worksheet.iter_rows(values_only=True))]

    # build dicts row by row, only with wanted headers
    enp_data: list[HouseSpecType] = []

    for row in curr_worksheet.iter_rows(values_only=True, min_row=2):
        row_dict = {ENP_TO_HOUSE_SPEC_KEY_MAP[h]: v for h, v in zip(headers, row) if
                    h in ENP_TO_HOUSE_SPEC_KEY_MAP.keys()}

        if row_dict['is_main'] == 0 or row_dict['address_number'] is None:
            continue
        # print(row_dict)

        house_spec_id = HouseSpecId_int(len(enp_data))

        year_of_construction = int(row_dict['year_of_construction'])

        new_house_spec: HouseSpecType = HouseSpecType(
            spec_id=house_spec_id,
            address_street=str(row_dict["address_street"]),
            address_number=int(row_dict["address_number"]),
            address_addendum=str(row_dict["address_addendum"]),
            floors=int(row_dict["floors"]),
            iwu_building_type=str(row_dict["iwu_building_type"]),
            iwu_building_age_class=str(row_dict["iwu_building_age_class"]),
            build_area=float(row_dict["build_area"]),
            living_area=float(row_dict["living_area"]),
            year_of_construction=year_of_construction if year_of_construction != 0 else -1,
            building_use=str(row_dict["building_use"]),
            is_protected=bool(row_dict["is_protected"]),
            all_energy_consumption_pa=float(row_dict["all_energy_consumption_pa"]),
            power_consumption_pa=float(row_dict["power_consumption_pa"]),
            pv_area=float(row_dict["pv_area"]),
            pv_power=float(row_dict["pv_power"]),
        )

        enp_data.append(new_house_spec)

    return enp_data


def load_house_specs() -> list[HouseSpecType]:
    # collect file names for path resolution
    raw_file_names: list[Path] = [ENP_DATA_FILE, ]
    cache_file_names: list[str] = [FILE_NAME_HOUSE_SPEC_DATA]

    # verify cache integrity and only load it when its valid
    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME, RAW_DATA_PATH, raw_file_names, cache_file_names)
    if is_valid:
        cached_data = read_cached_files(cache_file_names)

        curr_house_spec: list[HouseSpecType] = cached_data[FILE_NAME_HOUSE_SPEC_DATA]
    else:
        curr_house_spec = parse_enp_data()

        # Store to cache
        write_cached_files({
            FILE_NAME_HOUSE_SPEC_DATA: curr_house_spec,
        })

        # only after storing the newly processed file do we set the cache flag file for future runs
        save_cache_hash(CACHE_NAME, new_hash, new_meta)

    # we return the actual spec data and the map so every node can access its specific ones later
    return curr_house_spec


if __name__ == "__main__":
    import time

    DEBUG_FLAG = True

    dev_invalidate_cache_from_meta_file(CACHE_NAME)

    start = time.time()
    load_house_specs()
    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
