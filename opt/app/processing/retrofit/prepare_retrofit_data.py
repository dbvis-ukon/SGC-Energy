import copy
import warnings
from collections import Counter, defaultdict
from pathlib import Path

from app.config.base_paths import RAW_DATA_PATH
from app.data_models.back_end_model_data import BackendCleanedPlotDataPayload
from app.caching.cache_helper import validate_cache, save_cache_hash, read_cached_files, \
    write_cached_files
from app.constants.iwu import ORDER_BUILDING_SIZES
from app.data_models.processing_types import *
from app.processing.retrofit.input_retrofit_helper import convert_to_input_house

# Cache file names
CACHE_NAME = "input_house_data"
FILE_NAME_INPUT_HOUSES_DATA = "input_houses"
FILE_NAME_MERGED_BUILDINGS_DATA = "merged_buildings"
FILE_NAME_RETROFIT_MEASURES_USUAL_DATA = "retrofit_measures_usual"
FILE_NAME_RETROFIT_MEASURES_ADVANCED_DATA = "retrofit_measures_advanced"


def get_all_uses(data: list[dict]) -> Counter:
    uses = []
    for d in data:
        uses.append(d["meta"]["use"])
    return Counter(uses)


def convert_to_input_retrofit_model(cleaned_data: BackendCleanedPlotDataPayload,
                                    tabula_houses: TabulaHouses,
                                    tabula_measures_usual: TabulaHouses,
                                    tabula_measures_advanced: TabulaHouses,
                                    merge_plot: bool = False) -> tuple[
    list[InputHouseData], list[MergedBuildingData], list[RetrofitData], list[RetrofitData]]:
    input_houses: list[InputHouseData] = []
    merged_buildings: list[MergedBuildingData] = []
    retrofit_measures_usual: list[RetrofitData] = []
    retrofit_measures_advanced: list[RetrofitData] = []
    buildings_by_id = {b["id"]: b for b in cleaned_data["buildings"]}

    for plot in cleaned_data["plots"]:
        # if plot["meta"]["use"] == "Wohnbauflaeche":
        id_merge = []
        id_plot = plot["id"]
        for id_house in plot["house_buildings"]:
            house = buildings_by_id[id_house]
            house_use = house["meta"]["use"]
            if house_use not in ["Wohnhaus", "Wohn- und Geschäftsgebäude", "Wohn- und Bürogebäude",
                                 "Wohn- und Betriebsgebäude"]:
                continue
            meta = house["meta"]
            if meta["iwu_age"] is None or meta["iwu_size"] is None:
                warnings.warn("[Processing] Missing iwu_age/iwu_size for house {}. Excluded.".format(id_house))
                continue
            id_merge.append(id_house)

        if not id_merge:
            continue

        buildings = [buildings_by_id[i] for i in id_merge]
        input_houses_merged, merged_buildings_plot, measures_usual_merged, measures_advanced_merged = get_input_house_data_for_plot(
            buildings, id_plot,
            tabula_houses,
            tabula_measures_usual,
            tabula_measures_advanced,
            merge_plot=merge_plot
        )

        input_houses.extend(input_houses_merged)
        merged_buildings.extend(merged_buildings_plot)
        retrofit_measures_usual.extend(measures_usual_merged)
        retrofit_measures_advanced.extend(measures_advanced_merged)

    return input_houses, merged_buildings, retrofit_measures_usual, retrofit_measures_advanced


def get_tabula_data_for_house(tabula_houses: TabulaHouses,
                              tabula_measures_usual: TabulaHouses,
                              tabula_measures_advanced: TabulaHouses,
                              iwu_age: str, iwu_size: str) -> tuple[
                                                                        InputHouseData, RetrofitData, RetrofitData] | None:
    start_index = ORDER_BUILDING_SIZES.index(iwu_size)

    for b_size in ORDER_BUILDING_SIZES[start_index:]:
        tab_house = getattr(getattr(tabula_houses.building_size, b_size), iwu_age)
        if tab_house is not None:
            tab_measure_usual = getattr(getattr(tabula_measures_usual.building_size, b_size), iwu_age)
            tab_measure_advanced = getattr(getattr(tabula_measures_advanced.building_size, b_size), iwu_age)
            return tab_house, tab_measure_usual, tab_measure_advanced
    return None


def get_input_house_data_for_plot(
        buildings: list[CleanBuildingData], id_plot: int,
        tabula_houses: TabulaHouses,
        tabula_measures_usual: TabulaHouses,
        tabula_measures_advanced: TabulaHouses,
        merge_plot=False) -> tuple[
    list[InputHouseData], list[MergedBuildingData], list[RetrofitData], list[RetrofitData]]:
    input_houses: list[InputHouseData] = []
    retrofit_measures_usual: list[RetrofitData] = []
    retrofit_measures_advanced: list[RetrofitData] = []
    if merge_plot:
        merged_buildings: list[MergedBuildingData] = merge_buildings(buildings, id_plot)
    else:
        merged_buildings: list[MergedBuildingData] = [
            MergedBuildingData(**building,
                               id_plot=id_plot,
                               ids_merged=[building["id"]])
            for building in buildings]

    for house in merged_buildings:
        iwu_age = house["meta"]["iwu_age"]
        iwu_size = house["meta"]["iwu_size"]
        tabula_house, tabula_measure_usual, tabula_measure_advanced = get_tabula_data_for_house(
            tabula_houses, tabula_measures_usual, tabula_measures_advanced, iwu_age, iwu_size)
        input_house, retrofit_measure_usual, retrofit_measure_advanced = convert_to_input_house(
            house, tabula_house, tabula_measure_usual, tabula_measure_advanced)
        input_houses.append(input_house)
        retrofit_measures_usual.append(retrofit_measure_usual)
        retrofit_measures_advanced.append(retrofit_measure_advanced)

    return input_houses, merged_buildings, retrofit_measures_usual, retrofit_measures_advanced


def merge_buildings(buildings: list[CleanBuildingData], id_plot: int) -> list[MergedBuildingData]:
    grouped_buildings = group_buildings_by_address(buildings)
    merged_houses: list[MergedBuildingData] = []
    for group in grouped_buildings.values():
        # buildings: list[CleanBuildingData] = group.items()
        merged_house: MergedBuildingData = copy.deepcopy(group[0])
        ids_merged: list[int] = [merged_house["id"]]
        # part_id is per building: shift to keep ids unique in the merged house
        offset = 1 + max((p["part_id"] for p in merged_house["volume"]["parts"]), default=-1)
        for house in group[1:]:
            ids_merged.append(house["id"])
            merged_house["surfaces"]["base_area"] += house["surfaces"]["base_area"]
            for e in ["wall_area", "roof_area"]:
                merged_house["surfaces"][e].extend({**s, "part_id": s["part_id"] + offset}
                                                   for s in house["surfaces"][e])
            for v in ['box_volume', 'roof_volume']:
                merged_house["volume"][v] += house["volume"][v]
            merged_house["volume"]["parts"].extend({**p, "part_id": p["part_id"] + offset}
                                                   for p in house["volume"]["parts"])
            offset += 1 + max((p["part_id"] for p in house["volume"]["parts"]), default=-1)

        for height in ['box_height', 'roof_height', 'total_height']:
            merged_house["volume"][height] = max([house["volume"][height] for house in group])

        merged_house["meta"]["heritage_protected"] = any(house["meta"]["heritage_protected"] for house in group)
        merged_house["id_plot"] = id_plot
        merged_house["ids_merged"] = ids_merged
        merged_houses.append(merged_house)

    return merged_houses


def group_buildings_by_address(buildings: list[CleanBuildingData]):
    grouped = defaultdict(list)

    for item in buildings:
        key_dict = item["meta"]["address"]
        key = tuple(sorted(key_dict.items()))
        grouped[key].append(item)
    return dict(grouped)


def load_input_retrofit_model(cleaned_data: BackendCleanedPlotDataPayload,
                              tabula_houses: TabulaHouses,
                              tabula_measures_usual: TabulaHouses,
                              tabula_measures_advanced: TabulaHouses) -> tuple[
    list[InputHouseData], list[RetrofitData], list[RetrofitData], list[MergedBuildingData]]:
    # collect file names for path resolution
    raw_file_names: list[Path] = []
    cache_file_names: list[str] = [FILE_NAME_INPUT_HOUSES_DATA, FILE_NAME_MERGED_BUILDINGS_DATA,
                                   FILE_NAME_RETROFIT_MEASURES_USUAL_DATA, FILE_NAME_RETROFIT_MEASURES_ADVANCED_DATA]

    # verify cache integrity and only load it when its valid
    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME, RAW_DATA_PATH, raw_file_names, cache_file_names)
    if is_valid:
        cached_data = read_cached_files(cache_file_names)
        curr_input_houses: list[InputHouseData] = [InputHouseData(**item) for item in
                                                   cached_data[FILE_NAME_INPUT_HOUSES_DATA]]
        curr_merged_buildings: list[MergedBuildingData] = [MergedBuildingData(**item) for item in
                                                           cached_data[FILE_NAME_MERGED_BUILDINGS_DATA]]
        curr_retrofit_measures_usual: list[RetrofitData] = [RetrofitData(**item) for item in
                                                            cached_data[FILE_NAME_RETROFIT_MEASURES_USUAL_DATA]]
        curr_retrofit_measures_advanced: list[RetrofitData] = [RetrofitData(**item) for item in
                                                               cached_data[FILE_NAME_RETROFIT_MEASURES_ADVANCED_DATA]]
    else:
        curr_input_houses, curr_merged_buildings, curr_retrofit_measures_usual, curr_retrofit_measures_advanced = convert_to_input_retrofit_model(
            cleaned_data, tabula_houses, tabula_measures_usual, tabula_measures_advanced, merge_plot=False)
        # Store to cache
        write_cached_files({
            FILE_NAME_INPUT_HOUSES_DATA: [item.model_dump() for item in curr_input_houses],
            FILE_NAME_MERGED_BUILDINGS_DATA: [item for item in curr_merged_buildings],
            FILE_NAME_RETROFIT_MEASURES_USUAL_DATA: [item.model_dump() for item in curr_retrofit_measures_usual],
            FILE_NAME_RETROFIT_MEASURES_ADVANCED_DATA: [item.model_dump() for item in curr_retrofit_measures_advanced],
        })

        # only after storing the newly processed file do we set the cache flag file for future runs
        save_cache_hash(CACHE_NAME, new_hash, new_meta)

    return curr_input_houses, curr_retrofit_measures_usual, curr_retrofit_measures_advanced, curr_merged_buildings
