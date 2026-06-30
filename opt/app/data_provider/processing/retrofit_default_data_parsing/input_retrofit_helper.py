import copy
import math
from typing import cast, Any
from collections import defaultdict


from app.data_models.back_end_model_data import CleanPlotData, CleanBuildingData, OrientedSurfaceArea
from app.data_provider.processing.processing_constants.retrofit_constants import PROCESSING_VALUE_MAP, ZENSUS_VALUE_MAP, DIN_NORM_TABLE_MAP
from app.data_provider.processing.processing_types import *
from app.data_models.retrofit_model import *
from app.helper.helper_functions import deep_update_dict
from app.opt_solver.retrofit_math_model.retrofit_din_calc import reference_values_calc_helper


def convert_to_input_house(building: CleanBuildingData|MergedBuildingData,
                           tabula_house: InputHouseData,
                           tabula_retrofit_measure: RetrofitData) -> tuple[InputHouseData,RetrofitData]:
    tab_house = tabula_house.model_dump()
    retrofit_measure = tabula_retrofit_measure.model_dump()

    address_house = building["meta"]["address"]
    address_string = address_house["street"] + " " + str(address_house["number"]) + address_house["addendum"]

    house_data: dict[str,Any] = {"id": building["id"],"name":address_string}
    retrofit_measure["id"] = building["id"]
    retrofit_measure["name"] = address_string

    envl: dict[str,Any] = {"floor": {"A": {"total": building["surfaces"]["base_area"]}},
            "basem_wall": {"A": {"total": 0}}}

    get_diverse_input_data(house_data, building, tab_house)

    # pre-compute per-orientation roof params for TR-type roofs (loc_therm == "ext")
    is_tr_roof = tab_house["envl"]["roof"]["loc_therm"] == "ext"
    if is_tr_roof:
        roof_surface = building["surfaces"]["roof_area"]
        roof_F_f_orient, roof_f_incl_double, roof_beta_orient = get_roof_orient_params(roof_surface, glazing="double")
        _, roof_f_incl_triple, _ = get_roof_orient_params(roof_surface, glazing="triple")

    for e in EnvelopeBase.model_fields.keys():
        if e in ["floor", "basem_wall"]:
            continue
        window_share = 0
        door_area = 0
        window = False
        door = False

        if e in ["roof", "roof_window"]:
            a = "roof_area"
            if is_tr_roof:
                window_share = tab_house["envl"]["roof_window"]["A"]["share"]
            else:
                window_share = 0
            if e == "roof_window":
                window = True
            elif e == "roof" and not is_tr_roof:
                envl[e] = envl["floor"]
                continue

        if e in ["ext_wall", "window", "door"]:
            a = "wall_area"
            window_share = tab_house["envl"]["window"]["A"]["share"]
            if e == "window":
                window = True
            else:
                door_area = tab_house["envl"]["door"]["A"]["total"]
                if e == "door":
                    door = True

        surface = building["surfaces"][a]
        surface_orientation = get_orientation(surface,
                                              window_share = window_share,
                                              door_area = door_area,
                                              window = window,
                                              door = door)
        surface_total = sum([v for v in surface_orientation.values()])
        envl[e] = {"A": {"total": surface_total, "orientation": surface_orientation}}
        if is_tr_roof:
            if e == "roof":
                envl[e]["F_f"] = roof_F_f_orient
                envl[e]["beta"] = roof_beta_orient.model_dump()
            if e == "roof_window":
                envl[e]["f_incl"] = roof_f_incl_double
                envl[e]["beta"] = roof_beta_orient.model_dump()
                retrofit_measure["envl"][e]["f_incl"] = roof_f_incl_triple.model_dump()

    house_data["envl"] = envl

    # get n_hu, n_f, V_e, A_living
    # if house_data["id"] ==729:
    #     print("stop")


    input_house =  deep_update_dict(tab_house,house_data)
    # get missing data from DIN
    #input_house = reference_values_calc_helper(input_house)
    return InputHouseData(**input_house),RetrofitData(**retrofit_measure)

def _interp_f_incl(inclination: float, glazing: str) -> float:
    """Linearly interpolate f_incl from DIN-TS 18599-2 Table 7 for a given inclination and glazing type."""
    table = DIN_NORM_TABLE_MAP["f_incl"][glazing]
    angles = sorted(table.keys())
    if inclination <= angles[0]:
        return table[angles[0]]
    if inclination >= angles[-1]:
        return table[angles[-1]]
    for i in range(len(angles) - 1):
        a0, a1 = angles[i], angles[i + 1]
        if a0 <= inclination <= a1:
            t = (inclination - a0) / (a1 - a0)
            return table[a0] + t * (table[a1] - table[a0])
    return 1.0


def get_roof_orient_params(surface: list[OrientedSurfaceArea],
                           glazing: str) -> tuple[Orientation, Orientation, Orientation]:
    """Compute per-orientation F_f, f_incl, and beta from roof inclination data in one pass.

    Uses the same orientation bucketing as get_orientation(). Per bucket, the
    area-weighted average inclination determines:
      - F_f: DIN_NORM_TABLE_MAP["F_f"]["horizontal"] if avg_incl <= threshold, else "vertical"
      - f_incl: linear interpolation in DIN_NORM_TABLE_MAP["f_incl"][glazing] (Table 7)
      - beta: exact area-weighted average inclination in degrees (for solar irradiance interpolation)

    Returns (F_f_orient, f_incl_orient, beta_orient) as Orientation objects.
    """
    F_f_map = DIN_NORM_TABLE_MAP["F_f"]
    threshold = F_f_map["inclination_threshold"]
    f_h, f_v = F_f_map["horizontal"], F_f_map["vertical"]
    bucket_filters = {
        "horizontal": lambda p: p["inclination"] == 0,
        "south":      lambda p: 157.5 <= p["orientation"] < 202.5,
        "southeast":  lambda p: 112.5 <= p["orientation"] < 157.5,
        "southwest":  lambda p: 202.5 <= p["orientation"] < 247.5,
        "east":       lambda p: 67.5  <= p["orientation"] < 112.5,
        "west":       lambda p: 247.5 <= p["orientation"] < 292.5,
        "northwest":  lambda p: 292.5 <= p["orientation"] < 337.5,
        "northeast":  lambda p: 22.5  <= p["orientation"] < 67.5,
        "north":      lambda p: 337.5 <= p["orientation"] or (p["orientation"] < 22.5 and p["inclination"] != 0),
    }
    f_f_values: dict[str, float] = {}
    f_incl_values: dict[str, float] = {}
    beta_values: dict[str, float] = {}
    for o, filt in bucket_filters.items():
        parts = [p for p in surface if filt(p)]
        total_area = sum(p["area"] for p in parts)
        if total_area == 0:
            f_f_values[o] = f_h
            f_incl_values[o] = _interp_f_incl(0.0, glazing)  # default: horizontal
            beta_values[o] = 0.0
        else:
            avg_incl = sum(p["area"] * p["inclination"] for p in parts) / total_area
            f_f_values[o] = f_h if avg_incl <= threshold else f_v
            f_incl_values[o] = _interp_f_incl(avg_incl, glazing)
            beta_values[o] = avg_incl
    return Orientation(**f_f_values), Orientation(**f_incl_values), Orientation(**beta_values)


def get_orientation(surface: list[OrientedSurfaceArea], window_share: float = 0,
                    door_area: float = 0, window = False, door = False) -> dict:
    if window:
        share = window_share
    else:
        share = 1-window_share

    surface_orientation = {
        "horizontal": sum([parts["area"] for parts in surface if parts["inclination"] == 0]) if not window else 0,
        "south": sum([parts["area"] for parts in surface if 157.5 <= parts["orientation"] < 202.5]) * share,
        "southeast": sum([parts["area"] for parts in surface if 112.5 <= parts["orientation"] < 157.5]) * share,
        "southwest": sum([parts["area"] for parts in surface if 202.5 <= parts["orientation"] < 247.5]) * share,
        "east": sum([parts["area"] for parts in surface if 67.5 <= parts["orientation"] < 112.5]) * share,
        "west": sum([parts["area"] for parts in surface if 247.5 <= parts["orientation"] < 292.5]) * share,
        "northwest": sum([parts["area"] for parts in surface if 292.5 <= parts["orientation"] < 337.5]) * share,
        "northeast": sum([parts["area"] for parts in surface if 22.5 <= parts["orientation"] < 67.5]) * share,
        "north": sum([parts["area"] for parts in surface if 337.5 <= parts["orientation"] or
                      parts["orientation"] < 22.5 and parts["inclination"] != 0]) * share
    }

    if door or door_area:
        for k,v in surface_orientation.items():
            if v >= door_area:
                if door:
                   door_orientation = {k:0 for k in surface_orientation.keys()}
                   door_orientation[k] = door_area
                   surface_orientation = door_orientation
                else:
                    surface_orientation[k] = v - door_area
                break
    return surface_orientation

def get_diverse_input_data(house_data:dict, building:CleanBuildingData, tab_house:dict):

    n_f = building["meta"]["floors"]
    n_f_guess = math.floor(building["volume"]["box_height"]/PROCESSING_VALUE_MAP["h_storey"])
    if n_f is not None and n_f > 0.0:
        house_data["n_f"] = n_f
    else:
        house_data["n_f"] =  n_f_guess
        if tab_house["envl"]["roof"]["loc_therm"] == "ext" and building["volume"]["roof_height"] >= PROCESSING_VALUE_MAP["h_storey"]:
            house_data["n_f"] += 1

    house_data["V_e"] = building["volume"]["box_volume"]
    if tab_house["envl"]["roof"]["loc_therm"] == "ext":
        house_data["V_e"] += building["volume"]["roof_volume"]

    house_data["h_room"] = tab_house["h_room"]
    house_data = reference_values_calc_helper(house_data)

    n_hu = math.floor(house_data["A_living"] / ZENSUS_VALUE_MAP["area_av_hu"])
    house_data["n_hu"] = n_hu if n_hu > 0 else 1


if __name__ == "__main__":
    from app.opt_solver.retrofit_math_model.parameter_values.test_houses import get_merged_building
    from app.data_provider.processing.retrofit_default_data_parsing.tabula_parser import load_tabula_houses

    building = get_merged_building()
    tabula_houses, tabula_measures = load_tabula_houses()

    iwu_size = building["meta"]["iwu_type"]  # "MFH"
    iwu_age  = building["meta"]["iwu_age_class"]  # "E"

    from app.data_provider.processing.processing_constants.retrofit_constants import IWU_TYPE_TRANSLATION_MAP
    tabula_size = IWU_TYPE_TRANSLATION_MAP.get(iwu_size, iwu_size)
    tab_house    = getattr(getattr(tabula_houses.building_size, tabula_size), iwu_age)
    tab_measure  = getattr(getattr(tabula_measures.building_size, tabula_size), iwu_age)

    # override to TR-type roof to observe F_f / f_incl computation
    tab_house_dict = tab_house.model_dump()
    tab_house_dict["envl"]["roof"]["loc_therm"] = "ext"
    tab_house_dict["envl"]["roof_window"]["loc_therm"] = "ext"
    tab_house = tab_house.__class__(**tab_house_dict)

    tab_measure_dict = tab_measure.model_dump()
    tab_measure_dict["envl"]["roof"]["loc_ins"] = "ext"
    tab_measure_dict["envl"]["roof"]["spec"] = "pitched"
    tab_measure = tab_measure.__class__(**tab_measure_dict)

    input_house, retrofit_data = convert_to_input_house(building, tab_house, tab_measure)

    print("=== InputHouseData (id={}) ===".format(input_house.id))
    for e_name, e_val in input_house.envl.model_dump().items():
        print(f"  {e_name:12s}  loc_therm={e_val['loc_therm']!r:8s}  F_f={e_val['F_f']}  f_incl={e_val['f_incl']}")

    print("\n=== RetrofitData (id={}) ===".format(retrofit_data.id))
    for e_name, e_val in retrofit_data.envl.model_dump().items():
        f_incl = e_val.get("f_incl", "-")
        print(f"  {e_name:12s}  loc_ins={e_val['loc_ins']!r:8s}  f_incl={f_incl}")
    print("test")