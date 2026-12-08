from typing import TypedDict, Optional, Literal

# Envelope measure spec, mirrored in opt (ENVELOPE_MEASURES keys)
MeasureSpec = Literal[
    "rafter_and_extra_layer", "i_joists", "warm_roof", "warm_roof_replace",
    "accessible", "nonaccessible", "accessible_replace",
    "etics", "etics_replace", "cavity_fill", "interior",
    "top_screed", "top_floorboards", "below", "below_clad",
    "2wsv", "3wsv", "ph",
    "insulated", "insulated_ph",
]

# TABULA construction border, lowercased; mirrored in opt
Border = Literal["ext", "unh", "cellar", "soil"]


class TabulaBuildingData(TypedDict):
    id: int

    # Identification
    country_code: str
    data_type_code: str
    building_variant_code: str
    building_variant_number: int  # 1 = original state, 2 = usual, 3 = advanced refurbishment
    iwu_size: str  # SFH | TH | MFH | AB
    construction_year_class_code: str
    construction_year_first: int
    iwu_age: str  # A - L, derived from construction_year_class_code

    # Classification codes
    roof_type: Optional[str]
    infiltration_actual: Optional[str]
    code_roof_1: Optional[str]  # construction code, e.g. DE.Roof.ReEx.01.02
    code_roof_2: Optional[str]  # construction code, e.g. DE.Ceiling.ReEx.01.01
    code_wall_1: Optional[str]
    code_wall_2: Optional[str]
    code_wall_3: Optional[str]
    code_floor_1: Optional[str]
    code_floor_2: Optional[str]
    construction_border_roof_1: Optional[Border]
    construction_border_roof_2: Optional[Border]
    construction_border_wall_1: Optional[Border]
    construction_border_wall_2: Optional[Border]
    construction_border_wall_3: Optional[Border]
    construction_border_floor_1: Optional[Border]
    construction_border_floor_2: Optional[Border]
    attic_cond: Optional[str]  # - | N | P | C | NI | PI
    cellar_cond: Optional[str]  # - | N | P | C | NI | PI

    # General geometry
    v_c: Optional[float]
    v_estim_c: Optional[float]
    a_c_living: Optional[float]
    n_apartment: Optional[float]
    n_storey: Optional[float]
    h_room: Optional[float]

    # Thermal bridging
    delta_u_thermal_bridging_original: Optional[float]
    delta_u_thermal_bridging_refurbished: Optional[float]

    # Envelope areas
    a_calc_roof_1: Optional[float]
    a_calc_roof_2: Optional[float]
    a_calc_wall_1: Optional[float]
    a_calc_wall_2: Optional[float]
    a_calc_wall_3: Optional[float]
    a_calc_floor_1: Optional[float]
    a_calc_floor_2: Optional[float]
    a_calc_window_1: Optional[float]
    a_calc_window_2: Optional[float]
    a_calc_door_1: Optional[float]
    a_calc_window_horizontal: Optional[float]
    a_calc_window_east: Optional[float]
    a_calc_window_south: Optional[float]
    a_calc_window_west: Optional[float]
    a_calc_window_north: Optional[float]

    # Original U-values
    u_roof_1: Optional[float]
    u_roof_2: Optional[float]
    u_wall_1: Optional[float]
    u_wall_2: Optional[float]
    u_wall_3: Optional[float]
    u_floor_1: Optional[float]
    u_floor_2: Optional[float]
    u_window_1: Optional[float]
    u_window_2: Optional[float]
    u_door_1: Optional[float]

    # Original g-values
    g_gl_n_window_1: Optional[float]
    g_gl_n_window_2: Optional[float]

    # Existing insulation thickness, display only
    d_insulation_roof_1: Optional[float]
    d_insulation_roof_2: Optional[float]
    d_insulation_wall_1: Optional[float]
    d_insulation_wall_2: Optional[float]
    d_insulation_wall_3: Optional[float]
    d_insulation_floor_1: Optional[float]
    d_insulation_floor_2: Optional[float]

    # Existing resistance incl. R_add (= 1 / U_Actual of V1)
    r_before_roof_1: Optional[float]
    r_before_roof_2: Optional[float]
    r_before_wall_1: Optional[float]
    r_before_wall_2: Optional[float]
    r_before_wall_3: Optional[float]
    r_before_floor_1: Optional[float]
    r_before_floor_2: Optional[float]

    # Additional resistance of bordering unheated space
    r_add_unheated_space_roof_1: Optional[float]
    r_add_unheated_space_roof_2: Optional[float]
    r_add_unheated_space_wall_1: Optional[float]
    r_add_unheated_space_wall_2: Optional[float]
    r_add_unheated_space_wall_3: Optional[float]
    r_add_unheated_space_floor_1: Optional[float]
    r_add_unheated_space_floor_2: Optional[float]

    # Refurbishment insulation thickness
    d_insulation_measure_roof_1: Optional[float]
    d_insulation_measure_roof_2: Optional[float]
    d_insulation_measure_wall_1: Optional[float]
    d_insulation_measure_wall_2: Optional[float]
    d_insulation_measure_wall_3: Optional[float]
    d_insulation_measure_floor_1: Optional[float]
    d_insulation_measure_floor_2: Optional[float]

    # Refurbishment measure codes, e.g. DE.Wall.Insulation12cm.01
    code_measure_roof_1: Optional[str]
    code_measure_roof_2: Optional[str]
    code_measure_wall_1: Optional[str]
    code_measure_wall_2: Optional[str]
    code_measure_wall_3: Optional[str]
    code_measure_floor_1: Optional[str]
    code_measure_floor_2: Optional[str]

    # Refurbishment measure types: Add | Replace
    measure_type_roof_1: Optional[str]
    measure_type_roof_2: Optional[str]
    measure_type_wall_1: Optional[str]
    measure_type_wall_2: Optional[str]
    measure_type_wall_3: Optional[str]
    measure_type_floor_1: Optional[str]
    measure_type_floor_2: Optional[str]

    # Opening measure codes, e.g. DE.Window.2p-LowE-arg.01
    code_measure_window_1: Optional[str]
    code_measure_window_2: Optional[str]
    code_measure_door_1: Optional[str]

    # Standard measure spec of V2/V3, key of ENVELOPE_MEASURES in opt
    measure_roof_1: Optional[MeasureSpec]
    measure_roof_2: Optional[MeasureSpec]
    measure_wall_1: Optional[MeasureSpec]
    measure_wall_2: Optional[MeasureSpec]
    measure_wall_3: Optional[MeasureSpec]
    measure_floor_1: Optional[MeasureSpec]
    measure_floor_2: Optional[MeasureSpec]
    measure_window_1: Optional[MeasureSpec]
    measure_window_2: Optional[MeasureSpec]
    measure_door_1: Optional[MeasureSpec]

    # Refurbishment g-values
    g_gl_n_measure_window_1: Optional[float]
    g_gl_n_measure_window_2: Optional[float]

    # Actual U-values of the variant
    u_actual_roof_1: Optional[float]
    u_actual_roof_2: Optional[float]
    u_actual_wall_1: Optional[float]
    u_actual_wall_2: Optional[float]
    u_actual_wall_3: Optional[float]
    u_actual_floor_1: Optional[float]
    u_actual_floor_2: Optional[float]
    u_actual_window_1: Optional[float]
    u_actual_window_2: Optional[float]
    u_actual_door_1: Optional[float]

    # Original state from V1 without R_add, u_existing = 1 / (r_0 + r_removable)
    u_existing_roof_1: Optional[float]
    u_existing_roof_2: Optional[float]
    u_existing_wall_1: Optional[float]
    u_existing_wall_2: Optional[float]
    u_existing_wall_3: Optional[float]
    u_existing_floor_1: Optional[float]
    u_existing_floor_2: Optional[float]

    # Bare construction incl. R_si + R_se, kept by every measure [m²K/W]
    r_0_roof_1: Optional[float]
    r_0_roof_2: Optional[float]
    r_0_wall_1: Optional[float]
    r_0_wall_2: Optional[float]
    r_0_wall_3: Optional[float]
    r_0_floor_1: Optional[float]
    r_0_floor_2: Optional[float]

    # Existing layers beyond r_0 (old insulation, infill, air gap), removed by Replace
    r_removable_roof_1: Optional[float]
    r_removable_roof_2: Optional[float]
    r_removable_wall_1: Optional[float]
    r_removable_wall_2: Optional[float]
    r_removable_wall_3: Optional[float]
    r_removable_floor_1: Optional[float]
    r_removable_floor_2: Optional[float]
