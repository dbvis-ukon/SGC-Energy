import math
from typing import Any, Optional

from app.data_models.back_end_model_data import CleanAddress, CleanBuildingData, OrientedSurfaceArea, VolumePartData
from app.constants.retrofit_defaults import PROCESSING_VALUE_MAP, ZENSUS_VALUE_MAP, ENVELOPE_MEASURES, \
    ROOF_MEASURES_BY_FORM
from app.constants.din_18599 import DIN_NORM_TABLE_MAP
from app.data_models.processing_types import *
from app.data_models.retrofit_model import *
from app.helper.helper_functions import deep_update_dict
from app.helper.reference_values import reference_values_calc_helper


# Display name of a building from its address and the address source
def get_address_name(address: CleanAddress) -> str:
    if address["source"] == "none":
        return "Ohne Adresse"
    name = f"{address['street']} {address['number']}{address['addendum'] or ''}"
    return f"{name} (Nebenbau)" if address["source"] == "plot" else name


def convert_to_input_house(building: CleanBuildingData|MergedBuildingData,
                           tabula_house: InputHouseData,
                           tabula_measure_usual: RetrofitData,
                           tabula_measure_advanced: RetrofitData,
                           attic_heated: Optional[bool] = None
                           ) -> tuple[InputHouseData, RetrofitData, RetrofitData]:
    tab_house = tabula_house.model_dump()
    if attic_heated is not None:
        tab_house["attic_heated"] = attic_heated
    retrofit_measures = [m.model_dump() for m in (tabula_measure_usual, tabula_measure_advanced)]

    address_string = get_address_name(building["meta"]["address"])

    heritage_protected = building["meta"]["heritage_protected"]
    house_data: dict[str,Any] = {"id": building["id"], "name": address_string,
                                 "heritage_protected": heritage_protected}
    for retrofit_measure in retrofit_measures:
        retrofit_measure["id"] = building["id"]
        retrofit_measure["name"] = address_string
    retrofit_envls = [m["envl"] for m in retrofit_measures]

    surfaces = building["surfaces"]
    parts = [p for p in building["volume"]["parts"] if p["base_area"] > 0]
    roof_types = get_part_roof_types(parts, surfaces["roof_area"], tab_house["attic_heated"])
    house_data["part_roof_types"] = roof_types
    part_storeys = get_part_storeys(parts)
    house_data["part_storeys"] = part_storeys

    get_diverse_input_data(house_data, building, tab_house, parts, roof_types, part_storeys)

    roof_form = _roof_form(surfaces["roof_area"], roof_types)
    tab_envl = tab_house["envl"]
    house_data["envl"] = {
        **_wall_envelope(surfaces["wall_area"], tab_envl),
        **_roof_envelope(surfaces["roof_area"], parts, roof_types, tab_envl, retrofit_envls),
        **_floor_envelope(surfaces["base_area"], tab_house["has_cellar"]),
    }
    for retrofit_envl in retrofit_envls:
        _update_preset_specs(retrofit_envl, roof_form, heritage_protected)
    house_data["allowed_specs"] = get_allowed_specs(roof_form, tab_envl, retrofit_envls,
                                                    heritage_protected).model_dump()

    input_house =  deep_update_dict(tab_house,house_data)
    usual, advanced = (RetrofitData(**m) for m in retrofit_measures)
    return InputHouseData(**input_house), usual, advanced

# Area of a single horizontal element with all orientations set.
def _horizontal_area(a: float) -> dict[str, Any]:
    return {"total": a, "orientation": {o: a if o == "horizontal" else 0.0 for o in Orientation.model_fields}}

# Oriented area entry of an element from LoD2 surfaces.
def _oriented_area(surface: list[OrientedSurfaceArea], **kwargs) -> dict[str, Any]:
    orientation = get_orientation(surface, **kwargs)
    return {"total": sum(orientation.values()), "orientation": orientation}

# Walls from LoD2 wall surfaces; LoD2 has nothing below ground.
def _wall_envelope(wall_surface: list[OrientedSurfaceArea], tab_envl: dict) -> dict[str, Any]:
    window_share = tab_envl["window"]["A"]["share"]
    door_area = tab_envl["door"]["A"]["total"]
    return {
        "ext_wall": {"A": _oriented_area(wall_surface, window_share=window_share, door_area=door_area)},
        "window": {"A": _oriented_area(wall_surface, window_share=window_share, window=True)},
        "door": {"A": _oriented_area(wall_surface, window_share=window_share, door_area=door_area, door=True)},
        "basem_wall": {"A": {"total": 0}},
        "ground_wall": {"A": {"total": 0}},
    }

# Roof form of the house: FR if flat roofs make up most of the exterior roof area, else TR.
def _roof_form(roof_surface: list[OrientedSurfaceArea], roof_types: dict[int, str]) -> str:
    ext_surface = [s for s in roof_surface if roof_types.get(s["part_id"]) != "UC"]
    a_fr = sum(_eff_area(s) for s in ext_surface if roof_types.get(s["part_id"]) == "FR")
    return "FR" if a_fr > 0.5 * sum(_eff_area(s) for s in ext_surface) else "TR"

# Roof per part: FR/TR surfaces -> roof + roof_window, UC base area -> ceiling.
def _roof_envelope(roof_surface: list[OrientedSurfaceArea], parts: list[VolumePartData],
                   roof_types: dict[int, str], tab_envl: dict,
                   retrofit_envls: list[dict]) -> dict[str, Any]:
    # TODO: flat_roof element for mixed roofs; U of FR parts still from TABULA construction
    ext_surface = [s for s in roof_surface if roof_types.get(s["part_id"]) != "UC"]
    a_ceiling = sum(p["base_area"] for p in parts if roof_types[p["part_id"]] == "UC")
    window_share = tab_envl["roof_window"]["A"]["share"]

    F_f, f_incl_double, beta = get_roof_orient_params(ext_surface, glazing="double")
    _, f_incl_triple, _ = get_roof_orient_params(ext_surface, glazing="triple")
    for retrofit_envl in retrofit_envls:
        retrofit_envl["roof_window"]["f_incl"] = f_incl_triple.model_dump()
    return {
        "roof": {"A": _oriented_area(ext_surface, window_share=window_share),
                 "F_f": F_f.model_dump(), "beta": beta.model_dump()},
        "roof_window": {"A": _oriented_area(ext_surface, window_share=window_share, window=True),
                        "f_incl": f_incl_double.model_dump(), "beta": beta.model_dump()},
        "ceiling": {"A": _horizontal_area(a_ceiling)},
    }

# Spec fitting the roof form and heritage rules, replacing a non-fitting one.
def _fitting_spec(e: str, spec: MeasureSpec, roof_form: str, heritage_protected: bool) -> MeasureSpec:
    if e == "roof" and spec not in ROOF_MEASURES_BY_FORM[roof_form]:
        spec = ROOF_MEASURES_BY_FORM[roof_form][0]
    alt = getattr(ENVELOPE_MEASURES, e)[spec].heritage_alt
    return alt if heritage_protected and alt else spec

# Replace non-fitting specs of a preset envelope in place, d capped at the new d_max.
def _update_preset_specs(envl: dict, roof_form: str, heritage_protected: bool) -> None:
    for e in OpaqueEnvelopeBase.model_fields:
        updated = []
        for m in envl[e]["insulation"]:
            spec = _fitting_spec(e, m["spec"], roof_form, heritage_protected)
            d_max = getattr(ENVELOPE_MEASURES, e)[spec].d_max
            updated.append({"spec": spec, "d": m["d"] if d_max is None else min(m["d"], d_max)})
        envl[e]["insulation"] = updated
    for e in set(EnvelopeBase.model_fields) - set(OpaqueEnvelopeBase.model_fields):
        if envl[e]["spec"]:
            envl[e]["spec"] = _fitting_spec(e, envl[e]["spec"], roof_form, heritage_protected)

# Catalog specs per element: roof by form, removal variants if removable or preset, heritage rules.
def get_allowed_specs(roof_form: str, house_envl: dict, preset_envls: list[dict],
                      heritage_protected: bool) -> EnvelopeBase[list[MeasureSpec]]:
    specs = {e: list(getattr(ENVELOPE_MEASURES, e)) for e in EnvelopeBase.model_fields}
    specs["roof"] = list(ROOF_MEASURES_BY_FORM[roof_form])
    for e in OpaqueEnvelopeBase.model_fields:
        measures = getattr(ENVELOPE_MEASURES, e)
        removable = (house_envl[e]["r_removable"] or 0) > 0
        preset_specs = {m["spec"] for envl in preset_envls for m in envl[e]["insulation"]}
        specs[e] = [s for s in specs[e] if removable or not measures[s].removal_variant or s in preset_specs]
    if heritage_protected:
        specs = {e: [s for s in s_list if getattr(ENVELOPE_MEASURES, e)[s].heritage_alt is None]
                 for e, s_list in specs.items()}
    return EnvelopeBase[list[MeasureSpec]](**specs)

# Base area to cellar_ceiling if a cellar exists, else to floor.
def _floor_envelope(base_area: float, has_cellar: Optional[bool]) -> dict[str, Any]:
    return {
        "floor": {"A": _horizontal_area(0.0 if has_cellar else base_area)},
        "cellar_ceiling": {"A": _horizontal_area(base_area if has_cellar else 0.0)},
    }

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
    f_f_values: dict[str, float] = {}
    f_incl_values: dict[str, float] = {}
    beta_values: dict[str, float] = {}
    for o in Orientation.model_fields:
        parts = [p for p in surface if _orientation_bucket(p) == o]
        total_area = sum(_eff_area(p) for p in parts)
        if total_area == 0:
            f_f_values[o] = f_h
            f_incl_values[o] = _interp_f_incl(0.0, glazing)  # default: horizontal
            beta_values[o] = 0.0
        else:
            avg_incl = sum(_eff_area(p) * p["inclination"] for p in parts) / total_area
            f_f_values[o] = f_h if avg_incl <= threshold else f_v
            f_incl_values[o] = _interp_f_incl(avg_incl, glazing)
            beta_values[o] = avg_incl
    return Orientation(**f_f_values), Orientation(**f_incl_values), Orientation(**beta_values)


def _eff_area(p: OrientedSurfaceArea) -> float:
    return p["area"] * (1.0 - (p["blocked_ratio"] or 0.0))

# Orientation bucket of a surface; flat surfaces are horizontal regardless of azimuth.
def _orientation_bucket(p: OrientedSurfaceArea) -> str:
    if p["inclination"] < PROCESSING_VALUE_MAP["flat_roof_inclination_threshold"]:
        return "horizontal"
    directions = ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"]
    return directions[int(((p["orientation"] + 22.5) % 360) // 45)]


def get_orientation(surface: list[OrientedSurfaceArea], window_share: float = 0,
                    door_area: float = 0, window = False, door = False) -> dict:
    if window:
        share = window_share
    else:
        share = 1-window_share

    surface_orientation = {o: 0.0 for o in Orientation.model_fields}
    for p in surface:
        surface_orientation[_orientation_bucket(p)] += _eff_area(p)
    for o in surface_orientation:
        if o == "horizontal":
            surface_orientation[o] = 0 if window else surface_orientation[o]
        else:
            surface_orientation[o] *= share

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

# Integer storeys n_G,i per part_id (DIN/TS 18599-1, 8.2.3).
def get_part_storeys(parts: list[VolumePartData]) -> dict[int, int]:
    h_storey = PROCESSING_VALUE_MAP["h_storey"]
    offset = PROCESSING_VALUE_MAP["h_storey_offset"]
    return {p["part_id"]: max(1, math.floor((p["eave_height"] - offset) / h_storey + 0.5))
            for p in parts}

# Flat if the projected-area-weighted roof inclination of the part is below threshold.
def _is_flat_part(part: VolumePartData, roof_surface: list[OrientedSurfaceArea]) -> bool:
    surfaces = [s for s in roof_surface if s["part_id"] == part["part_id"]]
    a_xy = [s["area"] * math.cos(math.radians(s["inclination"])) for s in surfaces]
    if sum(a_xy) <= 0:
        return False
    incl = sum(a * s["inclination"] for a, s in zip(a_xy, surfaces)) / sum(a_xy)
    return incl < PROCESSING_VALUE_MAP["flat_roof_inclination_threshold"]

# Roof type per part_id ("TR"|"FR"|"UC"): geometry flat/pitched, TABULA heated.
def get_part_roof_types(parts: list[VolumePartData], roof_surface: list[OrientedSurfaceArea],
                        attic_heated: Optional[bool]) -> dict[int, str]:
    # TODO: cold flat roofs (TABULA TH.04/05, AB.04/05/06) treated as warm roofs
    pitched_type = "TR" if attic_heated else "UC"
    return {p["part_id"]: "FR" if _is_flat_part(p, roof_surface) else pitched_type for p in parts}


def get_diverse_input_data(house_data:dict, building:CleanBuildingData, tab_house:dict,
                           parts: list[VolumePartData], roof_types: dict[int, str],
                           part_storeys: dict[int, int]):

    volume = building["volume"]
    house_data["V_e"] = volume["box_volume"] + sum(p["roof_volume"] for p in parts
                                                   if roof_types[p["part_id"]] != "UC")

    house_data["iwu_age"] = tab_house["iwu_age"]

    # DIN/TS 18599-1 eq. (36) with A_NGF,i ~ base_area_i * n_i
    a_total = sum(p["base_area"] for p in parts)
    if a_total > 0:
        n_f = math.floor(sum(p["base_area"] * part_storeys[p["part_id"]] for p in parts) / a_total + 0.5)
    else:
        n_f = 0
    house_data["n_f"] = max(1, n_f)

    house_data = reference_values_calc_helper(house_data)

    n_hu = math.floor(house_data["A_living"] / ZENSUS_VALUE_MAP["area_av_hu"])
    house_data["n_hu"] = n_hu if n_hu > 0 else 1
