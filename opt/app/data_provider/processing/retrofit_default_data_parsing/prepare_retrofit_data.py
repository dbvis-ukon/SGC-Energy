import warnings
import copy
from pathlib import Path

from typing import cast


from app.data_models.back_end_model_data import BackendCleanedPlotDataPayload
from app.data_provider.processing.retrofit_default_data_parsing.input_retrofit_helper import convert_to_input_house
from app.data_provider.caching.cache_helper import validate_cache, save_cache_hash, read_cached_files, \
    write_cached_files
from app.data_provider.processing.processing_types import *
from app.config.base_paths import RAW_DATA_PATH
from app.data_provider.processing.processing_constants.retrofit_constants import TABULA_CONSTRUCTION_YEAR_CLASS,IWU_TYPE_TRANSLATION_MAP,ORDER_BUIlDING_SIZES

from collections import Counter, defaultdict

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

def get_tabula_construction_year_class(year:int) -> str:
    for k,r in TABULA_CONSTRUCTION_YEAR_CLASS.items():
        if year in r:
            return k
    warnings.warn("[Processing] No iwu_age_class for year {}. iwu_age_class set to B".format(year))
    return "B"

def convert_to_input_retrofit_model(cleaned_data:BackendCleanedPlotDataPayload,
                                    tabula_houses:TabulaHouses,
                                    tabula_measures_usual: TabulaHouses,
                                    tabula_measures_advanced: TabulaHouses,
                                    merge_plot: bool = True) -> tuple[list[InputHouseData],list[MergedBuildingData],list[RetrofitData],list[RetrofitData]]:
    input_houses: list[InputHouseData] = []
    merged_buildings: list[MergedBuildingData] = []
    retrofit_measures_usual: list[RetrofitData] = []
    retrofit_measures_advanced: list[RetrofitData] = []

    for plot in cleaned_data["plots"]:
        if plot["meta"]["use"] == "Wohnbauflaeche":
            id_merge = []
            id_plot = plot["id"]
            for id_house in plot["house_buildings"]:
                house = cleaned_data["buildings"][id_house]
                house_use = house["meta"]["use"]
                if house_use in ["Wohnhaus","Wohn- und Geschäftsgebäude","Wohn- und Bürogebäude","Wohn- und Betriebsgebäude"]:
                    id_merge.append(id_house)

            if not id_merge:
                continue

            buildings = [cleaned_data["buildings"][i] for i in id_merge]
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

def get_tabula_data_for_house(tabula_houses:TabulaHouses,
                              tabula_measures_usual:TabulaHouses,
                              tabula_measures_advanced:TabulaHouses,
                              iwu_age_class:str,iwu_type:str) -> tuple[InputHouseData,RetrofitData,RetrofitData]|None:
    start_index = ORDER_BUIlDING_SIZES.index(iwu_type)

    for b_size in ORDER_BUIlDING_SIZES[start_index:]:
        tab_house = getattr(getattr(tabula_houses.building_size, b_size), iwu_age_class)
        if tab_house is not None:
            tab_measure_usual = getattr(getattr(tabula_measures_usual.building_size, b_size), iwu_age_class)
            tab_measure_advanced = getattr(getattr(tabula_measures_advanced.building_size, b_size), iwu_age_class)
            return tab_house, tab_measure_usual, tab_measure_advanced
    return None

def get_input_house_data_for_plot(
                                buildings:list[CleanBuildingData], id_plot: int,
                                tabula_houses:TabulaHouses,
                                tabula_measures_usual: TabulaHouses,
                                tabula_measures_advanced: TabulaHouses,
                                merge_plot = False) -> tuple[list[InputHouseData],list[MergedBuildingData],list[RetrofitData],list[RetrofitData]]:
    input_houses: list[InputHouseData] = []
    retrofit_measures_usual: list[RetrofitData] = []
    retrofit_measures_advanced: list[RetrofitData] = []
    if merge_plot:
        merged_buildings:list[MergedBuildingData] = merge_buildings(buildings,id_plot)
    else:
        merged_buildings:list[MergedBuildingData] = [
                MergedBuildingData(**building,
                 id_plot= id_plot,
                 ids_merged= [building["id"]])
            for building in buildings]

    for house in merged_buildings:
        year = house["meta"]["build_year"]
        if year is None or year <= 1000:
            continue

        iwu_age_class = house["meta"]["iwu_age_class"] or get_tabula_construction_year_class(year)
        iwu_type = IWU_TYPE_TRANSLATION_MAP[house["meta"]["iwu_type"]] or "MFH"
        if house["meta"]["iwu_type"] is None:
            warnings.warn("[Processing] No iwu_type for house {}. iwu_type set to MFH".format(house["id"]))
        tabula_house, tabula_measure_usual, tabula_measure_advanced = get_tabula_data_for_house(
            tabula_houses, tabula_measures_usual, tabula_measures_advanced, iwu_age_class, iwu_type)
        input_house, retrofit_measure_usual = convert_to_input_house(house, tabula_house, tabula_measure_usual)
        _, retrofit_measure_advanced = convert_to_input_house(house, tabula_house, tabula_measure_advanced)
        input_houses.append(input_house)
        retrofit_measures_usual.append(retrofit_measure_usual)
        retrofit_measures_advanced.append(retrofit_measure_advanced)

    return input_houses, merged_buildings, retrofit_measures_usual, retrofit_measures_advanced

def merge_buildings(buildings:list[CleanBuildingData], id_plot:int) -> list[MergedBuildingData]:
    grouped_buildings= group_buildings_by_address(buildings)
    merged_houses:list[MergedBuildingData] = []
    for group in grouped_buildings.values():
        #buildings: list[CleanBuildingData] = group.items()
        merged_house: MergedBuildingData = copy.deepcopy(group[0])
        ids_merged: list[int] = [merged_house["id"]]
        for house in group[1:]:
            ids_merged.append(house["id"])
            merged_house["surfaces"]["base_area"] += house["surfaces"]["base_area"]
            for e in ["wall_area","roof_area"]:
                merged_house["surfaces"][e].extend(house["surfaces"][e])
            for v in ['box_volume','roof_volume']:
                merged_house["volume"][v] += house["volume"][v]

        for height in ['box_height','roof_height','total_height']:
            merged_house["volume"][height] = max([house["volume"][height] for house in group])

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

def load_input_retrofit_model(cleaned_data:BackendCleanedPlotDataPayload,
                              tabula_houses: TabulaHouses,
                              tabula_measures_usual: TabulaHouses,
                              tabula_measures_advanced: TabulaHouses) -> tuple[list[InputHouseData], list[RetrofitData], list[RetrofitData], list[MergedBuildingData]]:
    # collect file names for path resolution
    raw_file_names: list[Path] = []
    cache_file_names: list[str] = [FILE_NAME_INPUT_HOUSES_DATA, FILE_NAME_MERGED_BUILDINGS_DATA,
                                   FILE_NAME_RETROFIT_MEASURES_USUAL_DATA, FILE_NAME_RETROFIT_MEASURES_ADVANCED_DATA]

    # verify cache integrity and only load it when its valid
    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME, RAW_DATA_PATH, raw_file_names, cache_file_names)
    if is_valid:
        cached_data = read_cached_files(cache_file_names)
        curr_input_houses: list[InputHouseData] = [InputHouseData(**item) for item in cached_data[FILE_NAME_INPUT_HOUSES_DATA]]
        curr_merged_buildings: list[MergedBuildingData] = [MergedBuildingData(**item) for item in cached_data[FILE_NAME_MERGED_BUILDINGS_DATA]]
        curr_retrofit_measures_usual: list[RetrofitData] = [RetrofitData(**item) for item in cached_data[FILE_NAME_RETROFIT_MEASURES_USUAL_DATA]]
        curr_retrofit_measures_advanced: list[RetrofitData] = [RetrofitData(**item) for item in cached_data[FILE_NAME_RETROFIT_MEASURES_ADVANCED_DATA]]
    else:
        curr_input_houses, curr_merged_buildings, curr_retrofit_measures_usual, curr_retrofit_measures_advanced = convert_to_input_retrofit_model(
            cleaned_data, tabula_houses, tabula_measures_usual, tabula_measures_advanced, merge_plot=True)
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