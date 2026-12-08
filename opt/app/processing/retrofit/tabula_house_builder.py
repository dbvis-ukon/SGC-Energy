import warnings
from typing import Any, Optional

from app.data_models.back_end_model_data import BackendTabulaBuildingData, BackendTabulaPayload, Border
from app.data_models.retrofit_model import EnvelopeBase, OpaqueEnvelopeBase, InputHouseData, \
    RetrofitMeasureSelection
from app.data_models.processing_types import TabulaHouses, BuildingSizeType
from app.constants.iwu import IWU_HINZ_VALUE_MAP
from app.constants.retrofit_defaults import PROCESSING_VALUE_MAP, ENVELOPE_MEASURES
from app.constants.din_18599 import DIN_NORM_TABLE_MAP, DIN_NORM_VALUE_MAP_GEN, DIN_NORM_VALUE_MAP_HEAT, \
    DIN_NORM_VALUE_MAP_HEAT_CONSTR, DIN_NORM_VALUE_MAP_HOT_WATER


# Opaque element -> (TABULA component, [own border, fallback borders for U]).
ENVELOPE_BORDERS = OpaqueEnvelopeBase[tuple[str, list[Border]]](
    roof=("roof", ["ext", "unh"]),
    ceiling=("roof", ["unh", "ext"]),
    ext_wall=("wall", ["ext", "cellar", "soil"]),
    basem_wall=("wall", ["cellar", "soil", "ext"]),
    ground_wall=("wall", ["soil", "cellar", "ext"]),
    floor=("floor", ["soil", "cellar"]),
    cellar_ceiling=("floor", ["cellar", "soil"]),
)
OPAQUE_ELEMENTS = tuple(OpaqueEnvelopeBase.model_fields)
TABULA_SLOT_COUNT = {"roof": 2, "wall": 3, "floor": 2}


# True for the generic reference building (Gen.ReEx.001) of a size/age class.
def _is_reference_building(tabula_building: BackendTabulaBuildingData) -> bool:
    parts = tabula_building["building_variant_code"].split(".")
    return parts[4] == "Gen" and parts[6] == "001"

# Area-weighted mean of a TABULA window value (u, g, ...) over both window slots.
def _window_value(tabula_building: BackendTabulaBuildingData, prefix: str) -> Optional[float]:
    areas = {i: tabula_building[f"a_calc_window_{i}"] or 0 for i in (1, 2)}
    a_total = sum(areas.values())
    if a_total == 0:
        return tabula_building[f"{prefix}_window_1"]
    return sum(a * (tabula_building[f"{prefix}_window_{i}"] or 0) for i, a in areas.items()) / a_total

# TABULA values per envelope element; roof_window is derived from window later.
def _envelope_values(tabula_building: BackendTabulaBuildingData) -> dict[str, dict[str, Optional[float]]]:
    slots = {(c, tabula_building[f"construction_border_{c}_{i}"]): f"{c}_{i}"
             for c, n in TABULA_SLOT_COUNT.items() for i in range(1, n + 1)}
    values = {}
    for e, (component, borders) in ENVELOPE_BORDERS:
        own = slots.get((component, borders[0]))
        # without own construction (e.g. ground_wall) U and R come from the next border
        constr = next((s for b in borders
                       if (s := slots.get((component, b))) and tabula_building[f"u_existing_{s}"]), None)
        values[e] = {
            "a_calc": (tabula_building[f"a_calc_{own}"] or 0) if own else 0,
            "d_measure": (tabula_building[f"d_insulation_measure_{own}"] or 0) if own else 0,
            "measure": tabula_building[f"measure_{own}"] if own else None,
            "u_existing": tabula_building[f"u_existing_{constr}"] if constr else None,
            "r_0": tabula_building[f"r_0_{constr}"] if constr else None,
            "r_removable": tabula_building[f"r_removable_{constr}"] if constr else None,
            "d_existing": (tabula_building[f"d_insulation_{constr}"] or 0) if constr else 0,
        }
    main_window = max((1, 2), key=lambda i: tabula_building[f"a_calc_window_{i}"] or 0)
    values["window"] = {
        "a_calc": (tabula_building["a_calc_window_1"] or 0) + (tabula_building["a_calc_window_2"] or 0),
        "measure": tabula_building[f"measure_window_{main_window}"],
        "u_existing": _window_value(tabula_building, "u"),
        "g": _window_value(tabula_building, "g_gl_n"),
    }
    values["door"] = {"u_existing": tabula_building["u_door_1"], "measure": tabula_building["measure_door_1"]}
    return values


def add_envelope_constants(house_data: dict, tabula_building: BackendTabulaBuildingData):
    if tabula_building["iwu_size"] in ["SFH", "TH"]:
        house_size = "SFH"
    else:
        house_size = "MFH"

    F_f = DIN_NORM_TABLE_MAP["F_f"]
    # template has no geometry: roof pitch from TABULA, overridden from LoD2 per building
    is_tr = tabula_building["roof_type"] == "TR"

    for e in EnvelopeBase.model_fields.keys():
        el = house_data["envl"].setdefault(e, {"A": {"total": 0}})
        el["A"].setdefault("orientation", {})
        el.setdefault("U", 0)
        A_total = el["A"]["total"]

        # openings always border exterior air
        border = getattr(ENVELOPE_BORDERS, e)[1][0] if e in OPAQUE_ELEMENTS else "ext"
        el["loc_therm"] = border
        el["F_X"] = DIN_NORM_TABLE_MAP["F_X"]["ext" if border == "ext" else "unheated"]

        if e in ["ext_wall", "roof_window"] or (e == "roof" and is_tr):
            el["A"]["orientation"] = {o: A_total / 4 for o in ["south", "east", "west", "north"]}
        elif e == "roof":
            el["A"]["orientation"] = {"horizontal": A_total}
        elif e == "door":
            A_door = IWU_HINZ_VALUE_MAP[e][house_size]
            el["A"] = {"total": A_door, "orientation": {"north": A_door}}

        if e in ["window", "roof_window"]:
            el["A"]["av"] = IWU_HINZ_VALUE_MAP[e]["av"][house_size]

        if e in ["roof", "roof_window"]:
            el["F_f"] = F_f["horizontal"]
        elif e in ["floor", "cellar_ceiling"]:
            el["F_f"] = F_f["ground"]
        else:
            el["F_f"] = F_f["vertical"]

        if e in ["ceiling", "floor", "cellar_ceiling"] or (e == "roof" and not is_tr):
            el["beta"] = 0.0
        elif e in ["roof", "roof_window"]:
            el["beta"] = 45.0
        else:
            el["beta"] = 90.0


    # roof window
    house_data["envl"]["roof_window"]["g"] = house_data["envl"]["window"]["g"]
    house_data["envl"]["roof_window"]["U"] = house_data["envl"]["window"]["U"]

    # window share
    house_data["envl"]["roof_window"]["A"]["share"] = IWU_HINZ_VALUE_MAP["roof_window"]["share"][house_size]
    house_data["envl"]["window"]["A"]["share"] =  (house_data["envl"]["window"]["A"]["total"] /
                                                   (house_data["envl"]["window"]["A"]["total"] +
                                                    house_data["envl"]["ext_wall"]["A"]["total"]+
                                                    house_data["envl"]["door"]["A"]["total"]))

def get_n_50_and_q_50(tabula_building: BackendTabulaBuildingData) -> tuple[None | float, None | float]:

    if tabula_building["infiltration_actual"] == "Minimal":
        n_50 = DIN_NORM_TABLE_MAP["n_50"]["Ib"]
        q_50 = DIN_NORM_TABLE_MAP["q_50"]["Ib"]
    elif tabula_building["infiltration_actual"] == "Low":
        n_50 = DIN_NORM_TABLE_MAP["n_50"]["Ia"]
        q_50 = DIN_NORM_TABLE_MAP["q_50"]["Ia"]
    elif tabula_building["infiltration_actual"] == "Medium":
        n_50 = DIN_NORM_TABLE_MAP["n_50"]["II"]
        q_50 = DIN_NORM_TABLE_MAP["q_50"]["II"]
    elif tabula_building["infiltration_actual"] == "High":
        n_50 = DIN_NORM_TABLE_MAP["n_50"]["III"]
        q_50 = DIN_NORM_TABLE_MAP["q_50"]["III"]

    if tabula_building["v_estim_c"] <= 1500:
        return n_50, None
    else:
        return None, q_50

def get_heating_constants(tabula_building: BackendTabulaBuildingData) -> dict:

    if tabula_building["construction_year_first"] <= 1994:
        d_constr = DIN_NORM_VALUE_MAP_HEAT_CONSTR["old"]
    else:
        d_constr = DIN_NORM_VALUE_MAP_HEAT_CONSTR["new"]

    if tabula_building["construction_year_first"] > 1995:
        year = 1996
    elif 1995 >= tabula_building["construction_year_first"] >= 1980:
        year = 1995
    else:
        year = 1979
    d_U = DIN_NORM_TABLE_MAP["h"]["U"]["insulated"][year]
    d = {**d_constr, "U": d_U, "c": DIN_NORM_TABLE_MAP["h"]["c"][DIN_NORM_VALUE_MAP_HEAT["net_type"]]}
    return d

def get_domestic_hot_water_constants(tabula_building: BackendTabulaBuildingData) -> dict:
    if tabula_building["construction_year_first"] > 1995:
        year = 1996
    elif 1995 >= tabula_building["construction_year_first"] >= 1980:
        year = 1995
    else:
        year = 1979
    d_U = DIN_NORM_TABLE_MAP["w"]["U"]["insulated"][year]
    d = {**DIN_NORM_VALUE_MAP_HOT_WATER,
         "U": d_U,
         "c": DIN_NORM_TABLE_MAP["w"]["c"][DIN_NORM_VALUE_MAP_HOT_WATER["net_type"]],
         "storage_age": max(tabula_building["construction_year_first"], PROCESSING_VALUE_MAP["storage_age_min"])}
    return d

def build_house_data(tabula_building: BackendTabulaBuildingData) -> InputHouseData:
    values = _envelope_values(tabula_building)
    opaque = {e: {"A": {"total": values[e]["a_calc"]}, "U": values[e]["u_existing"],
                  "r_0": values[e]["r_0"], "r_removable": values[e]["r_removable"],
                  "d_existing": values[e]["d_existing"]}
              for e in OPAQUE_ELEMENTS}

    house_data: dict[str, Any] = {
        "id": -1,
        "name": tabula_building["building_variant_code"],
        "iwu_size": tabula_building["iwu_size"],
        "iwu_age": tabula_building["iwu_age"],
        # TODO: attic_cond "-" (TABULA assumes flat) mapped to UC as the cautious choice
        "attic_heated": tabula_building["attic_cond"] in ("C", "P", "PI", "NI"),
        # TODO: heated cellars (cellar_cond C / P / PI / NI) treated as unheated
        "has_cellar": (tabula_building["cellar_cond"] not in ("-", None)
                       and values["cellar_ceiling"]["a_calc"] > 0),
        "V_e": tabula_building["v_c"],
        "A_living": tabula_building["a_c_living"],
        "n_hu": tabula_building["n_apartment"],
        "n_f": tabula_building["n_storey"],
        "U_TB": tabula_building["delta_u_thermal_bridging_original"],
        "envl": {
            **opaque,
            "window": {
                "A": {
                    "total": values["window"]["a_calc"],
                    "orientation": {
                        "horizontal": tabula_building["a_calc_window_horizontal"],
                        "east": tabula_building["a_calc_window_east"],
                        "south": tabula_building["a_calc_window_south"],
                        "west": tabula_building["a_calc_window_west"],
                        "north": tabula_building["a_calc_window_north"],
                    },
                },
                "U": values["window"]["u_existing"],
                "g": values["window"]["g"],
            },
            # area set from IWU in add_envelope_constants
            "door": {"A": {"total": 0}, "U": values["door"]["u_existing"]},
        },
    }

    # Default for envelope orientations
    add_envelope_constants(house_data, tabula_building)

    # Fill DIN norm parameter
    house_data = {**house_data, **DIN_NORM_VALUE_MAP_GEN}

    n_50, q_50 = get_n_50_and_q_50(tabula_building)
    house_data["n_50"] = n_50
    house_data["q_50"] = q_50

    if tabula_building["iwu_size"] in ["SFH", "TH"]:
        house_data["q_I"] = DIN_NORM_TABLE_MAP["q_I"]["SFH"]
    else:
        house_data["q_I"] = DIN_NORM_TABLE_MAP["q_I"]["MFH"]

    d_h = get_heating_constants(tabula_building)
    d_w = get_domestic_hot_water_constants(tabula_building)
    house_data["h"] = {**DIN_NORM_VALUE_MAP_HEAT, **d_h}
    house_data["w"] = {**d_w}

    return InputHouseData(**house_data)

def build_houses(tabula_buildings: list[BackendTabulaBuildingData]) -> TabulaHouses:
    tabula_houses = {"id": -1, "name": "Tabula Houses",
                     "building_size": {k: {} for k in BuildingSizeType.model_fields.keys()}}

    for tabula_building in tabula_buildings:
        if tabula_building["building_variant_number"] != 1 or not _is_reference_building(tabula_building):
            continue
        size, age = tabula_building["iwu_size"], tabula_building["iwu_age"]
        tabula_houses["building_size"][size][age] = build_house_data(tabula_building)

    return TabulaHouses(**tabula_houses)

########################## retrofit measures ###############################

def get_heating_constants_retrofit() -> dict:
    d_constr = DIN_NORM_VALUE_MAP_HEAT_CONSTR["new"]
    d_U = DIN_NORM_TABLE_MAP["h"]["U"]["insulated"][1996]
    d = {**d_constr, "U": d_U}
    return d

def get_domestic_hot_water_constants_retrofit() -> dict:
    d_U = DIN_NORM_TABLE_MAP["w"]["U"]["insulated"][1996]
    d = {"U": d_U}
    return d

# Insulation list of one element from the TABULA standard measure, empty without one.
def _insulation(e: str, spec: Optional[str], d: float, variant_code: str) -> list[dict[str, Any]]:
    if not spec or not d:
        return []
    measures = getattr(ENVELOPE_MEASURES, e)
    if spec not in measures:
        warnings.warn(f"{variant_code}: measure {spec} not available for {e}, skipped")
        return []
    d_max = measures[spec].d_max
    if d_max is not None and d > d_max:
        warnings.warn(f"{variant_code}: {e} {spec} d = {d} m exceeds d_max = {d_max} m, capped")
        d = d_max
    return [{"spec": spec, "d": d}]

def build_retrofit_data(tabula_building: BackendTabulaBuildingData) -> dict[str, Any]:
    values = _envelope_values(tabula_building)
    code = tabula_building["building_variant_code"]
    opaque = {e: {"insulation": _insulation(e, values[e]["measure"], values[e]["d_measure"], code)}
              for e in OPAQUE_ELEMENTS}

    retrofit_data: dict[str, Any] = {
        "id": -1,
        "name": tabula_building["building_variant_code"],
        "U_TB": tabula_building["delta_u_thermal_bridging_refurbished"],
        "envl": {
            **opaque,
            "window": {"spec": values["window"]["measure"]},
            # no TABULA data for roof windows: same measure as windows
            "roof_window": {"spec": values["window"]["measure"]},
            "door": {"spec": values["door"]["measure"]},
        },
    }

    n_50, q_50 = get_n_50_and_q_50(tabula_building)
    retrofit_data["n_50"] = n_50
    retrofit_data["q_50"] = q_50

    d_h = get_heating_constants_retrofit()
    d_w = get_domestic_hot_water_constants_retrofit()
    retrofit_data["h"] = {**d_h}
    retrofit_data["w"] = {**d_w}

    retrofit_data["pre_applied"] = RetrofitMeasureSelection.select_none()
    retrofit_data["to_apply"] = RetrofitMeasureSelection.select_all()

    return retrofit_data

def build_measures(tabula_buildings: list[BackendTabulaBuildingData], variant: int) -> TabulaHouses:
    tabula_measures = {"id": -1, "name": "Tabula Houses",
                     "building_size": {k: {} for k in BuildingSizeType.model_fields.keys()}}

    for tabula_building in tabula_buildings:
        if tabula_building["building_variant_number"] != variant or not _is_reference_building(tabula_building):
            continue
        size, age = tabula_building["iwu_size"], tabula_building["iwu_age"]
        tabula_measures["building_size"][size][age] = build_retrofit_data(tabula_building)

    return TabulaHouses(**tabula_measures)

def build_tabula_houses(tabula_data: BackendTabulaPayload) -> tuple[TabulaHouses, TabulaHouses, TabulaHouses]:
    tabula_buildings = tabula_data["buildings"]
    tabula_houses = build_houses(tabula_buildings)
    tabula_measures_usual = build_measures(tabula_buildings, variant=2)
    tabula_measures_advanced = build_measures(tabula_buildings, variant=3)
    return tabula_houses, tabula_measures_usual, tabula_measures_advanced
