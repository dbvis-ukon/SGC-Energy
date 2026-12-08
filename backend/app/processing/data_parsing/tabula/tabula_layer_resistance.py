from typing import Optional

from app.processing.data_parsing.tabula.tabula_types import TabulaBuildingData, MeasureSpec

SLOTS = ("roof_1", "roof_2", "wall_1", "wall_2", "wall_3", "floor_1", "floor_2", "window_1", "window_2", "door_1")

# Existing insulation [W/(mK)]: WLG 045 before class J, WLS 035 from J (EnEV 2002)
LAMBDA_OLD = 0.045
LAMBDA_OLD_FROM_J = 0.035
CLASS_INDEX_J = 10
LAMBDA_WOOD = 0.13
WOOD_SHARE_CAVITY = 0.15
WOOD_SHARE_EXTRA_LAYER = 0.03
RAFTER_HEIGHT = 0.12

# Minimum R_0 of the bare construction incl. R_si + R_se [m²K/W]
R_0_MIN = {
    "pitched_roof": 0.26,
    "flat_roof": 0.21,
    "top_ceiling": 0.27,
    "cellar_ceiling": 0.44,
    "ground_slab": 0.30,
    "masonry_wall": 0.346,
}
DEFAULT_KIND = {"Roof": "pitched_roof", "Ceiling": "top_ceiling", "Wall": "masonry_wall", "Floor": "cellar_ceiling"}
CODE_KIND = {
    "DE.Roof.ReEx.05.02": "flat_roof",
    "DE.Roof.ReEx.06.02": "flat_roof",
    "DE.Roof.ReEx.11.04": "flat_roof",
    "DE.Wall.ReEx.05.01": "timber_wall",
    "DE.Floor.ReEx.11.01": "ground_slab",
}
ZONE_MODEL_KINDS = ("pitched_roof", "timber_wall")

# Fixed R_0 where non-insulation layers are removable too
R_0_OVERRIDE = {
    "DE.Roof.ReEx.01.02": 0.385,  # clay infill
    "DE.Roof.ReEx.03.02": 0.200,  # brick infill incl. plaster
    "DE.Wall.ReEx.03.02": 0.534,  # cavity air gap
    "DE.Wall.ReEx.08.06": 0.703,  # ETICS render
    "DE.Wall.ReEx.10.04": 0.346,  # facing shell
}

# Wall measure variants by TABULA measure code suffix
WALL_MEASURE_SPEC: dict[str, MeasureSpec] = {
    "Insulation08cm.02": "interior",
    "Insulation08cm.03": "cavity_fill",
    "Insulation08cm.04": "interior",
}
# Opening measure by TABULA code family, e.g. DE.Window.3p-LowE-arg.01 -> 3p-LowE-arg
OPENING_MEASURE_SPEC: dict[str, MeasureSpec] = {
    "2p-LowE-arg": "2wsv",
    "3p-LowE-arg": "3wsv",
    "3pInsulatedFrame": "ph",
    "Insulated": "insulated",
}
DOOR_PH_CODES = ("DE.Door.Insulated.03",)  # U 0.8, others 1.3-1.8
# TABULA says Add, but V3 replaces the old insulation
CEILING_REPLACE_V3 = ("DE.Ceiling.ReEx.08.02", "DE.Ceiling.ReEx.09.02", "DE.Ceiling.ReEx.10.02")


# True for window and door slots, which have no layer resistances.
def _is_opening(slot: str) -> bool:
    return slot.startswith(("window", "door"))


# Construction kind of a TABULA code, e.g. DE.Floor.ReEx.11.01 -> ground_slab.
def _kind(code: str) -> str:
    return CODE_KIND.get(code) or DEFAULT_KIND[code.split(".")[1]]


# Resistance of existing insulation of thickness d, rafter zone model for timber kinds.
def _r_insulation(code: str, kind: str, d: float) -> float:
    lam = LAMBDA_OLD_FROM_J if int(code.split(".")[3]) >= CLASS_INDEX_J else LAMBDA_OLD
    if kind not in ZONE_MODEL_KINDS:
        return d / lam
    lam_cavity = (1 - WOOD_SHARE_CAVITY) * lam + WOOD_SHARE_CAVITY * LAMBDA_WOOD
    lam_extra = (1 - WOOD_SHARE_EXTRA_LAYER) * lam + WOOD_SHARE_EXTRA_LAYER * LAMBDA_WOOD
    d_cavity = min(d, RAFTER_HEIGHT)
    return d_cavity / lam_cavity + (d - d_cavity) / lam_extra


# (u_existing, r_0, r_removable) of one slot in original state, Nones if unknown.
def slot_layer_resistances(code: Optional[str], u_actual: Optional[float], r_add: Optional[float],
                           d_ins: Optional[float]) -> tuple[Optional[float], Optional[float], Optional[float]]:
    if not code or not u_actual:
        return None, None, None
    r_total = 1 / u_actual - (r_add or 0)
    if code in R_0_OVERRIDE:
        r_0 = R_0_OVERRIDE[code]
    elif not d_ins:
        r_0 = r_total
    else:
        kind = _kind(code)
        r_0 = max(r_total - _r_insulation(code, kind, d_ins), R_0_MIN.get(kind, 0.0))
    r_0 = min(r_0, r_total)
    return 1 / r_total, r_0, r_total - r_0


# Standard measure spec of one slot (ENVELOPE_MEASURES key in opt), None without measure.
def slot_measure(slot: str, b: TabulaBuildingData) -> Optional[MeasureSpec]:
    measure_code, variant = b[f"code_measure_{slot}"], b["building_variant_number"]
    if variant == 1 or not measure_code:
        return None
    if _is_opening(slot):
        return "insulated_ph" if measure_code in DOOR_PH_CODES else OPENING_MEASURE_SPEC[measure_code.split(".")[2]]
    code, border = b[f"code_{slot}"], b[f"construction_border_{slot}"]
    if not code:
        return None
    kind = _kind(code)
    replace = b[f"measure_type_{slot}"] == "Replace"
    if slot in ("wall_2", "wall_3"):
        return "interior"
    if kind == "pitched_roof":
        return "i_joists" if "Ijoists" in measure_code else "rafter_and_extra_layer"
    if kind == "flat_roof":
        # pitched-roof measure on a flat roof is TABULA's zero-area default
        return "warm_roof_replace" if replace and "FlatRoof" in measure_code else "warm_roof"
    if kind == "top_ceiling":
        replace = replace or (variant == 3 and code in CEILING_REPLACE_V3)
        return "accessible_replace" if replace else "accessible"
    if kind in ("masonry_wall", "timber_wall"):
        spec = WALL_MEASURE_SPEC.get(measure_code.split(".", 2)[2])
        if spec:
            return spec
        # Masonry-* strips the old ETICS even where TABULA says Add (TH J V3)
        return "etics_replace" if replace or "Masonry-" in measure_code else "etics"
    if kind == "ground_slab" or border == "soil":
        return "top_screed"
    return "top_screed" if replace else "below"


# Adds measure_* to every variant from its own TABULA measure codes.
def add_standard_measures(tabula_data: list[TabulaBuildingData]) -> None:
    for b in tabula_data:
        for s in SLOTS:
            b[f"measure_{s}"] = slot_measure(s, b)


# Adds u_existing_*, r_0_*, r_removable_* to every variant from its original-state (V1) row.
def add_layer_resistances(tabula_data: list[TabulaBuildingData]) -> None:
    def building_key(b: TabulaBuildingData) -> str:
        return b["building_variant_code"].rsplit(".", 1)[0]

    originals = {building_key(b): b for b in tabula_data if b["building_variant_number"] == 1}
    for b in tabula_data:
        v1 = originals.get(building_key(b))
        for s in SLOTS:
            if _is_opening(s):
                continue
            values = slot_layer_resistances(v1[f"code_{s}"], v1[f"u_actual_{s}"],
                                            v1[f"r_add_unheated_space_{s}"],
                                            v1[f"d_insulation_{s}"]) if v1 else (None, None, None)
            b[f"u_existing_{s}"], b[f"r_0_{s}"], b[f"r_removable_{s}"] = values
