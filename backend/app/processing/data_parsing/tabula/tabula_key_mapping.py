TABULA_XLSX_KEY_MAPPING: dict[str, str] = {
    # Identification and filtering
    "Code_Country": "country_code",
    "Code_DataType_Building": "data_type_code",
    "Code_BuildingVariant": "building_variant_code",
    "Number_BuildingVariant": "building_variant_number",
    "Code_BuildingSizeClass": "iwu_size",
    "Code_ConstructionYearClass": "construction_year_class_code",
    "Year1_Building": "construction_year_first",

    # Classification codes
    "Code_RoofType": "roof_type",
    "Code_Infiltration_Actual": "infiltration_actual",
    "Code_Roof_1": "code_roof_1",
    "Code_Roof_2": "code_roof_2",
    "Code_Wall_1": "code_wall_1",
    "Code_Wall_2": "code_wall_2",
    "Code_Wall_3": "code_wall_3",
    "Code_Floor_1": "code_floor_1",
    "Code_Floor_2": "code_floor_2",
    "Code_ConstructionBorder_Roof_1": "construction_border_roof_1",
    "Code_ConstructionBorder_Roof_2": "construction_border_roof_2",
    "Code_ConstructionBorder_Wall_1": "construction_border_wall_1",
    "Code_ConstructionBorder_Wall_2": "construction_border_wall_2",
    "Code_ConstructionBorder_Wall_3": "construction_border_wall_3",
    "Code_ConstructionBorder_Floor_1": "construction_border_floor_1",
    "Code_ConstructionBorder_Floor_2": "construction_border_floor_2",
    "Code_AtticCond": "attic_cond",
    "Code_CellarCond": "cellar_cond",

    # General geometry
    "V_C": "v_c",
    "V_Estim_C": "v_estim_c",
    "A_C_living": "a_c_living",
    "n_Apartment": "n_apartment",
    "n_Storey": "n_storey",
    "h_room": "h_room",

    # Thermal bridging
    "delta_U_ThermalBridging_Original": "delta_u_thermal_bridging_original",
    "delta_U_ThermalBridging_Refurbished": "delta_u_thermal_bridging_refurbished",

    # Envelope areas [m²]
    "A_Calc_Roof_1": "a_calc_roof_1",
    "A_Calc_Roof_2": "a_calc_roof_2",
    "A_Calc_Wall_1": "a_calc_wall_1",
    "A_Calc_Wall_2": "a_calc_wall_2",
    "A_Calc_Wall_3": "a_calc_wall_3",
    "A_Calc_Floor_1": "a_calc_floor_1",
    "A_Calc_Floor_2": "a_calc_floor_2",
    "A_Calc_Window_1": "a_calc_window_1",
    "A_Calc_Window_2": "a_calc_window_2",
    "A_Calc_Door_1": "a_calc_door_1",
    "A_Calc_Window_Horizontal": "a_calc_window_horizontal",
    "A_Calc_Window_East": "a_calc_window_east",
    "A_Calc_Window_South": "a_calc_window_south",
    "A_Calc_Window_West": "a_calc_window_west",
    "A_Calc_Window_North": "a_calc_window_north",

    # Original U-values [W/(m²K)]
    "U_Roof_1": "u_roof_1",
    "U_Roof_2": "u_roof_2",
    "U_Wall_1": "u_wall_1",
    "U_Wall_2": "u_wall_2",
    "U_Wall_3": "u_wall_3",
    "U_Floor_1": "u_floor_1",
    "U_Floor_2": "u_floor_2",
    "U_Window_1": "u_window_1",
    "U_Window_2": "u_window_2",
    "U_Door_1": "u_door_1",

    # Original g-values
    "g_gl_n_Window_1": "g_gl_n_window_1",
    "g_gl_n_Window_2": "g_gl_n_window_2",

    # Existing insulation thickness [m]
    "d_Insulation_Roof_1": "d_insulation_roof_1",
    "d_Insulation_Roof_2": "d_insulation_roof_2",
    "d_Insulation_Wall_1": "d_insulation_wall_1",
    "d_Insulation_Wall_2": "d_insulation_wall_2",
    "d_Insulation_Wall_3": "d_insulation_wall_3",
    "d_Insulation_Floor_1": "d_insulation_floor_1",
    "d_Insulation_Floor_2": "d_insulation_floor_2",

    # Existing resistance incl. R_add (= 1 / U_Actual of V1) [m²K/W]
    "R_Before_Roof_1": "r_before_roof_1",
    "R_Before_Roof_2": "r_before_roof_2",
    "R_Before_Wall_1": "r_before_wall_1",
    "R_Before_Wall_2": "r_before_wall_2",
    "R_Before_Wall_3": "r_before_wall_3",
    "R_Before_Floor_1": "r_before_floor_1",
    "R_Before_Floor_2": "r_before_floor_2",

    # Additional resistance of bordering unheated space [m²K/W]
    "R_Add_UnheatedSpace_Roof_1": "r_add_unheated_space_roof_1",
    "R_Add_UnheatedSpace_Roof_2": "r_add_unheated_space_roof_2",
    "R_Add_UnheatedSpace_Wall_1": "r_add_unheated_space_wall_1",
    "R_Add_UnheatedSpace_Wall_2": "r_add_unheated_space_wall_2",
    "R_Add_UnheatedSpace_Wall_3": "r_add_unheated_space_wall_3",
    "R_Add_UnheatedSpace_Floor_1": "r_add_unheated_space_floor_1",
    "R_Add_UnheatedSpace_Floor_2": "r_add_unheated_space_floor_2",

    # Refurbishment insulation thickness [m]
    "d_Insulation_Measure_Roof_1": "d_insulation_measure_roof_1",
    "d_Insulation_Measure_Roof_2": "d_insulation_measure_roof_2",
    "d_Insulation_Measure_Wall_1": "d_insulation_measure_wall_1",
    "d_Insulation_Measure_Wall_2": "d_insulation_measure_wall_2",
    "d_Insulation_Measure_Wall_3": "d_insulation_measure_wall_3",
    "d_Insulation_Measure_Floor_1": "d_insulation_measure_floor_1",
    "d_Insulation_Measure_Floor_2": "d_insulation_measure_floor_2",

    # Refurbishment measure codes, e.g. DE.Wall.Insulation12cm.01
    "Code_Measure_Roof_1": "code_measure_roof_1",
    "Code_Measure_Roof_2": "code_measure_roof_2",
    "Code_Measure_Wall_1": "code_measure_wall_1",
    "Code_Measure_Wall_2": "code_measure_wall_2",
    "Code_Measure_Wall_3": "code_measure_wall_3",
    "Code_Measure_Floor_1": "code_measure_floor_1",
    "Code_Measure_Floor_2": "code_measure_floor_2",
    "Code_Measure_Window_1": "code_measure_window_1",
    "Code_Measure_Window_2": "code_measure_window_2",
    "Code_Measure_Door_1": "code_measure_door_1",

    # Refurbishment measure types (Add | Replace)
    "Code_MeasureType_Roof_1": "measure_type_roof_1",
    "Code_MeasureType_Roof_2": "measure_type_roof_2",
    "Code_MeasureType_Wall_1": "measure_type_wall_1",
    "Code_MeasureType_Wall_2": "measure_type_wall_2",
    "Code_MeasureType_Wall_3": "measure_type_wall_3",
    "Code_MeasureType_Floor_1": "measure_type_floor_1",
    "Code_MeasureType_Floor_2": "measure_type_floor_2",

    # Refurbishment g-values
    "g_gl_n_Measure_Window_1": "g_gl_n_measure_window_1",
    "g_gl_n_Measure_Window_2": "g_gl_n_measure_window_2",

    # Actual U-values of the variant [W/(m²K)]
    "U_Actual_Roof_1": "u_actual_roof_1",
    "U_Actual_Roof_2": "u_actual_roof_2",
    "U_Actual_Wall_1": "u_actual_wall_1",
    "U_Actual_Wall_2": "u_actual_wall_2",
    "U_Actual_Wall_3": "u_actual_wall_3",
    "U_Actual_Floor_1": "u_actual_floor_1",
    "U_Actual_Floor_2": "u_actual_floor_2",
    "U_Actual_Window_1": "u_actual_window_1",
    "U_Actual_Window_2": "u_actual_window_2",
    "U_Actual_Door_1": "u_actual_door_1",
}
