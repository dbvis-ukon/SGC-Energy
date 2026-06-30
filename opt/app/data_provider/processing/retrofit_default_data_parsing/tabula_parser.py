from openpyxl import load_workbook
import string
import copy

from app.config.base_paths import RAW_DATA_PATH
from app.data_provider.caching.cache_helper import validate_cache, save_cache_hash, read_cached_files, \
    write_cached_files, dev_invalidate_cache_from_meta_file
from app.data_provider.processing.processing_types import TabulaHouses,BuildingSizeType
from app.data_provider.processing.processing_constants.retrofit_constants import (
    TABULA_KEY_MAP, TABULA_KEY_MAP_FALLBACK,
    TABULA_RETROFIT_KEY_MAP, TABULA_RETROFIT_KEY_MAP_FALLBACK,
    TABULA_CONSTRUCTION_YEAR_CLASS, IWU_TYPE_TRANSLATION_MAP, ORDER_BUIlDING_SIZES,
    IWU_HINZ_VALUE_MAP, DIN_NORM_TABLE_MAP, DIN_NORM_VALUE_MAP_GEN,
    DIN_NORM_VALUE_MAP_HEAT, DIN_NORM_VALUE_MAP_HEAT_CONSTR, DIN_NORM_VALUE_MAP_HOT_WATER,
    SELECTION_NONE, SELECTION_ALL,
    TABULA_FALLBACK_TRIGGER,
)
from app.data_models.retrofit_model import *

# Raw Data file names
TABULA_FILE_NAME =  "tabula-calculator.xlsx"
TABULA_FILE = RAW_DATA_PATH / TABULA_FILE_NAME

# Cache file names
CACHE_NAME = "tabula_houses_data"
FILE_NAME_TABULA_HOUSE_DATA = "tabula_houses"
FILE_NAME_TABULA_MEASURES_USUAL_DATA = "tabula_measures_usual"
FILE_NAME_TABULA_MEASURES_ADVANCED_DATA = "tabula_measures_advanced"

def set_nested_dict(d: dict, keys: list[str], value: float, overwrite: bool = False):
    for key in keys[:-1]:
            if key not in d.keys():
                d[key] = {}
            d = d[key]
    if keys[-1] in d.keys() and not overwrite:
        d[keys[-1]] += value
    else:
        d[keys[-1]] = value

def add_envelope_constants(house_data: dict, tabula_house: dict):
    if tabula_house["Code_BuildingSizeClass"] in ["SFH", "TH"]:
        house_size = "SFH"
    else:
        house_size = "MFH"

    for e in EnvelopeBase.model_fields.keys():
        # Initialize empty envelope elements
        if e not in house_data["envl"].keys():
            house_data["envl"][e] = {
                "A":{"total": 0, "orientation": {}},
            }

        # envelope area orientation
        if e in ["roof","ext_wall","roof_window"]:
            house_data["envl"][e]["A"]["orientation"] = {}
            A_orientation = house_data["envl"][e]["A"]["total"] / 4
            if e == "roof" and tabula_house['Code_RoofType'] != "TR":
                A_orientation = 0
                if tabula_house['Code_RoofType'] == "FR":
                    house_data["envl"][e]["A"]["orientation"]["horizontal"] = house_data["envl"][e]["A"]["total"]
            house_data["envl"][e]["A"]["orientation"] = {
                    "south": A_orientation,
                    "east": A_orientation,
                    "west": A_orientation,
                    "north": A_orientation}
        # door orientation always to the north
        if e == "door":
            house_data["envl"][e]["A"] = {}
            house_data["envl"][e]["A"]["total"] = IWU_HINZ_VALUE_MAP[e][house_size]
            house_data["envl"][e]["A"]["orientation"] = {}
            house_data["envl"][e]["A"]["orientation"]["north"] = house_data["envl"][e]["A"]["total"]

        # share and average
        if e in ["window","roof_window"]:
            house_data["envl"][e]["A"]["av"] = IWU_HINZ_VALUE_MAP[e]["av"][house_size]

        # U (for roof_window see below)
        if "U" not in house_data["envl"][e].keys():
            house_data["envl"][e]["U"] = 0

        # F_X
        if e in ["roof"]:
            if tabula_house['Code_RoofType'] == "TR" or tabula_house['Code_RoofType'] == "FR":
                loc = "ext"
            else:
                loc = "unheated"
        elif e in ["ext_wall","window","roof_window","door"]:
            loc = "ext"
        elif e in ["basem_wall", "floor"]:
            loc = "unheated"
        house_data["envl"][e]["F_X"] = DIN_NORM_TABLE_MAP["F_X"][loc]

        # loc (element location) and F_f (radiation form factor to sky)
        F_f = DIN_NORM_TABLE_MAP["F_f"]
        if e == "floor":
            house_data["envl"][e]["loc_therm"] = "ground"
            house_data["envl"][e]["F_f"] = F_f["ground"]
        elif e == "basem_wall":
            house_data["envl"][e]["loc_therm"] = "int"
            house_data["envl"][e]["F_f"] = F_f["vertical"]
        elif e == "roof":
            model_loc = "ext" if loc == "ext" else "int"
            house_data["envl"][e]["loc_therm"] = model_loc
            house_data["envl"][e]["F_f"] = F_f["horizontal"] if model_loc == "ext" else F_f["vertical"]
        elif e == "roof_window":
            house_data["envl"][e]["loc_therm"] = "ext"
            house_data["envl"][e]["F_f"] = F_f["horizontal"]
        else:  # ext_wall, window, door
            house_data["envl"][e]["loc_therm"] = "ext"
            house_data["envl"][e]["F_f"] = F_f["vertical"]

        # beta: inclination from horizontal in degrees, rounded to solar irradiance table keys
        if e == "floor" or e == "basem_wall":
            house_data["envl"][e]["beta"] = 0.0 if e == "floor" else 90.0
        elif e == "roof":
            house_data["envl"][e]["beta"] = 45.0 if tabula_house['Code_RoofType'] == "TR" else 0.0
        elif e == "roof_window":
            house_data["envl"][e]["beta"] = 45.0
        else:  # ext_wall, window, door
            house_data["envl"][e]["beta"] = 90.0


    # roof window
    house_data["envl"]["roof_window"]["g"] = house_data["envl"]["window"]["g"]
    house_data["envl"]["roof_window"]["U"] = house_data["envl"]["window"]["U"]

    # window share
    house_data["envl"]["roof_window"]["A"]["share"] = IWU_HINZ_VALUE_MAP["roof_window"]["share"][house_size]
    house_data["envl"]["window"]["A"]["share"] =  (house_data["envl"]["window"]["A"]["total"] /
                                                   (house_data["envl"]["window"]["A"]["total"] +
                                                    house_data["envl"]["ext_wall"]["A"]["total"]+
                                                    house_data["envl"]["door"]["A"]["total"]))

def get_n_50_and_q_50(tabula_house: dict) -> tuple[None | float, None | float]:

    if tabula_house["Code_Infiltration_Actual"] == "Minimal":
        n_50 = DIN_NORM_TABLE_MAP["n_50"]["Ib"]
        q_50 = DIN_NORM_TABLE_MAP["q_50"]["Ib"]
    elif tabula_house["Code_Infiltration_Actual"] == "Low":
        n_50 = DIN_NORM_TABLE_MAP["n_50"]["Ia"]
        q_50 = DIN_NORM_TABLE_MAP["q_50"]["Ia"]
    elif tabula_house["Code_Infiltration_Actual"] == "Medium":
        n_50 = DIN_NORM_TABLE_MAP["n_50"]["II"]
        q_50 = DIN_NORM_TABLE_MAP["q_50"]["II"]
    elif tabula_house["Code_Infiltration_Actual"] == "High":
        n_50 = DIN_NORM_TABLE_MAP["n_50"]["III"]
        q_50 = DIN_NORM_TABLE_MAP["q_50"]["III"]

    if tabula_house['V_Estim_C'] <= 1500:
        return n_50, None
    else:
        return None, q_50

def get_heating_constants(tabula_house: dict) -> dict:

    if tabula_house["Year1_Building"] <= 1994:
        d_constr = DIN_NORM_VALUE_MAP_HEAT_CONSTR["old"]
    else:
        d_constr = DIN_NORM_VALUE_MAP_HEAT_CONSTR["new"]

    if tabula_house["Year1_Building"] > 1995:
        year = 1996
    elif 1995 >= tabula_house["Year1_Building"] >= 1980:
        year = 1995
    else:
        year = 1979
    d_U = DIN_NORM_TABLE_MAP["h"]["U"]["insulated"][year]
    d = {**d_constr, "U": d_U, "c": DIN_NORM_TABLE_MAP["h"]["c"][DIN_NORM_VALUE_MAP_HEAT["net_type"]]}
    return d

def get_domestic_hot_water_constants(tabula_house: dict) -> dict:
    if tabula_house["Year1_Building"] > 1995:
        year = 1996
    elif 1995 >= tabula_house["Year1_Building"] >= 1980:
        year = 1995
    else:
        year = 1979
    d_U = DIN_NORM_TABLE_MAP["w"]["U"]["insulated"][year]
    d = {**DIN_NORM_VALUE_MAP_HOT_WATER,
         "U": d_U,
         "c": DIN_NORM_TABLE_MAP["w"]["c"][DIN_NORM_VALUE_MAP_HOT_WATER["net_type"]],
         "storage_age": tabula_house["Year1_Building"]}
    return d

def parse_tabula_calculator_houses() -> TabulaHouses:
    curr_workbook = load_workbook(filename=TABULA_FILE, read_only=True, data_only=True)
    building_set = curr_workbook['Calc.Set.Building']
    headers = [cell for cell in next(building_set.iter_rows(values_only=True))]

    tabula_houses = {"id": -1, "name": "Tabula Houses",
                     "building_size":{k: {} for k in BuildingSizeType.model_fields.keys()}}
    tabula_year_class = {k:v for k,v in zip(range(1,26),list(string.ascii_uppercase))}

    for row in building_set.iter_rows(values_only=True,min_row=2):
        tabula_house = {k:v for k,v in zip(headers, row)}
        if tabula_house["Code_Country"] != "DE":
            continue
        type_region = tabula_house["Code_BuildingVariant"].split(".")[1]
        if (tabula_house['Number_BuildingVariant'] != 1 or
            type_region != "N" or tabula_house['Code_DataType_Building'] != "ReEx"):
            continue

        year_class = int(tabula_house["Code_ConstructionYearClass"].split(".")[1])
        house_data = {"id": tabula_houses["id"],
                      "iwu_size": tabula_house["Code_BuildingSizeClass"],
                      "iwu_age": tabula_year_class[year_class]}

        # Fill Tabula values
        for k, v in tabula_house.items():
            if k in TABULA_KEY_MAP.keys():
                set_nested_dict(house_data, TABULA_KEY_MAP[k], v)

        # Per-element fallback: if element area _1 is 0, overwrite with _2 values
        for element, trigger_key in TABULA_FALLBACK_TRIGGER.items():
            if not tabula_house.get(trigger_key):
                for k, v in tabula_house.items():
                    if k in TABULA_KEY_MAP_FALLBACK[element]:
                        set_nested_dict(house_data, TABULA_KEY_MAP_FALLBACK[element][k], v, overwrite=True)

        # Default for envelope orientations
        add_envelope_constants(house_data, tabula_house)

        # Fill DIN norm parameter
        house_data = {**house_data, **DIN_NORM_VALUE_MAP_GEN}

        n_50, q_50 = get_n_50_and_q_50(tabula_house)
        house_data["n_50"] = n_50
        house_data["q_50"] = q_50


        if tabula_house["Code_BuildingSizeClass"] in ["SFH", "TH"]:
            house_data["q_I"] = DIN_NORM_TABLE_MAP["q_I"]["SFH"]
        else:
            house_data["q_I"] = DIN_NORM_TABLE_MAP["q_I"]["MFH"]

        d_h = get_heating_constants(tabula_house)
        d_w = get_domestic_hot_water_constants(tabula_house)
        house_data["h"] = {**DIN_NORM_VALUE_MAP_HEAT, **d_h}
        house_data["w"] = {**d_w}

        #InputHouseData(**house_data)

        #print(house_data["name"])


        tabula_houses["building_size"][house_data["iwu_size"]][house_data["iwu_age"]] = InputHouseData(**house_data)

    return TabulaHouses(**tabula_houses)

########################## retrofit measures ###############################

def add_envelope_constants_retrofit(retrofit_data:dict, tabula_house:dict):
    if tabula_house["Code_BuildingSizeClass"] in ["SFH", "TH"]:
        house_size = "SFH"
    else:
        house_size = "MFH"

    for e in EnvelopeBase.model_fields.keys():
        if e not in retrofit_data["envl"].keys():
            retrofit_data["envl"][e] = {}
        spec = None
        if e == "roof":
            if tabula_house["Code_RoofType"] == "TR" or tabula_house["Code_RoofType"] == "FR":
                loc = "ext"
                spec = "pitched" if tabula_house["Code_RoofType"] == "TR" else "horizontal"

            elif tabula_house["Code_RoofType"] == "UC":
                loc = "int"
                spec = "accessible"
        if e == "ext_wall":
            loc ="ext"
        if e =="basem_wall":
            retrofit_data["envl"][e] = copy.deepcopy(retrofit_data["envl"]["floor"])
            loc = "int"
        if e == "floor":
            loc = "int"
            spec = tabula_house["Code_Estim_ConstructionBorder_Floor"].lower()
        if e == "window":
            loc = "ext"
            spec = "3WSV"
        if e == "roof_window":
            retrofit_data["envl"][e] = copy.deepcopy(retrofit_data["envl"]["window"])
            loc = "ext"
            spec = house_size
        if e == "door":
            loc = "ext"
            spec = house_size
        retrofit_data["envl"][e]["loc_ins"] = loc
        retrofit_data["envl"][e]["spec"] = spec

def get_heating_constants_retrofit() -> dict:
    d_constr = DIN_NORM_VALUE_MAP_HEAT_CONSTR["new"]
    d_U = DIN_NORM_TABLE_MAP["h"]["U"]["insulated"][1996]
    d = {**d_constr, "U": d_U}
    return d

def get_domestic_hot_water_constants_retrofit() -> dict:
    d_U = DIN_NORM_TABLE_MAP["w"]["U"]["insulated"][1996]
    d = {"U": d_U}
    return d



def parse_tabula_calculator_measures(variant: int = 3) -> TabulaHouses:
    curr_workbook = load_workbook(filename=TABULA_FILE, read_only=True, data_only=True)
    building_set = curr_workbook['Calc.Set.Building']
    headers = [cell for cell in next(building_set.iter_rows(values_only=True))]

    tabula_measures = {"id": -1, "name": "Tabula Houses",
                     "building_size": {k: {} for k in BuildingSizeType.model_fields.keys()}}
    tabula_year_class = {k: v for k, v in zip(range(1, 26), list(string.ascii_uppercase))}

    for row in building_set.iter_rows(values_only=True,min_row=2):
        tabula_house = {k:v for k,v in zip(headers, row)}
        if tabula_house["Code_Country"] != "DE":
            continue
        type_region = tabula_house["Code_BuildingVariant"].split(".")[1]
        if (tabula_house['Number_BuildingVariant'] != variant or
            type_region != "N" or tabula_house['Code_DataType_Building'] != "ReEx"):
            continue

        retrofit_data:dict[str,Any] = {"id":-1}
        for k, v in tabula_house.items():
            if k in TABULA_RETROFIT_KEY_MAP.keys():
                set_nested_dict(retrofit_data, TABULA_RETROFIT_KEY_MAP[k], v)

        # Per-element fallback: if element area _1 is 0, overwrite with _2 values
        for element, trigger_key in TABULA_FALLBACK_TRIGGER.items():
            if not tabula_house.get(trigger_key):
                for k, v in tabula_house.items():
                    if k in TABULA_RETROFIT_KEY_MAP_FALLBACK[element]:
                        set_nested_dict(retrofit_data, TABULA_RETROFIT_KEY_MAP_FALLBACK[element][k], v, overwrite=True)

        n_50, q_50 = get_n_50_and_q_50(tabula_house)
        retrofit_data["n_50"] = n_50
        retrofit_data["q_50"] = q_50

        add_envelope_constants_retrofit(retrofit_data, tabula_house)

        d_h = get_heating_constants_retrofit()
        d_w = get_domestic_hot_water_constants_retrofit()
        retrofit_data["h"] = {**d_h}
        retrofit_data["w"] = {**d_w}

        retrofit_data["pre_applied"] = SELECTION_NONE
        retrofit_data["to_apply"] = SELECTION_ALL

        year_class = int(tabula_house["Code_ConstructionYearClass"].split(".")[1])
        tabula_measures["building_size"][tabula_house["Code_BuildingSizeClass"]][
            tabula_year_class[year_class]] = retrofit_data

    return TabulaHouses(**tabula_measures)

def load_tabula_houses() -> tuple[TabulaHouses, TabulaHouses, TabulaHouses]:
    # collect file names for path resolution
    raw_file_names: list[Path] = [TABULA_FILE_NAME, ]
    cache_file_names: list[str] = [FILE_NAME_TABULA_HOUSE_DATA, FILE_NAME_TABULA_MEASURES_USUAL_DATA, FILE_NAME_TABULA_MEASURES_ADVANCED_DATA]

    # verify cache integrity and only load it when its valid
    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME, RAW_DATA_PATH, raw_file_names, cache_file_names)
    if is_valid:
        cached_data = read_cached_files(cache_file_names)

        curr_tabula_houses: TabulaHouses = TabulaHouses(**cached_data[FILE_NAME_TABULA_HOUSE_DATA])
        curr_tabula_measures_usual: TabulaHouses = TabulaHouses(**cached_data[FILE_NAME_TABULA_MEASURES_USUAL_DATA])
        curr_tabula_measures_advanced: TabulaHouses = TabulaHouses(**cached_data[FILE_NAME_TABULA_MEASURES_ADVANCED_DATA])
    else:
        curr_tabula_houses: TabulaHouses = parse_tabula_calculator_houses()
        curr_tabula_measures_usual: TabulaHouses = parse_tabula_calculator_measures(variant=2)
        curr_tabula_measures_advanced: TabulaHouses = parse_tabula_calculator_measures(variant=3)

        # Store to cache
        write_cached_files({
            FILE_NAME_TABULA_HOUSE_DATA: curr_tabula_houses.model_dump(),
            FILE_NAME_TABULA_MEASURES_USUAL_DATA: curr_tabula_measures_usual.model_dump(),
            FILE_NAME_TABULA_MEASURES_ADVANCED_DATA: curr_tabula_measures_advanced.model_dump(),
        })

        # only after storing the newly processed file do we set the cache flag file for future runs
        save_cache_hash(CACHE_NAME, new_hash, new_meta)

    return curr_tabula_houses, curr_tabula_measures_usual, curr_tabula_measures_advanced

if __name__ == "__main__":
    parse_tabula_calculator_houses()
    parse_tabula_calculator_measures(variant=2)
    parse_tabula_calculator_measures(variant=3)
