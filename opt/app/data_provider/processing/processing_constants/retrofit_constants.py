# Source: 2015 IWU Hinz: Kosten energierelevanter Bau und Anlagenteile bei der energetischen Modernisierung von Altbauten

TABULA_KEY_MAP = {
    # 'Code_RoofType': 'Code_RoofType',
    # 'Code_AtticCond': 'Code_AtticCond',
    # 'Code_CellarCond': 'Code_CellarCond',
    'Code_BuildingVariant': ['name'],  #
    'V_C': ['V_e'],  # ^^
    'A_C_living': ['A_living'],  # ^^
    'n_Apartment': ['n_hu'],
    'n_Storey': ['n_f'],
    'h_room': ['h_room'],
    'delta_U_ThermalBridging_Original': ['U_TB'],
    'A_Calc_Roof_1': ["envl" ,"roof", "A", "total"],
    #'A_Calc_Roof_2': ["envl" ,"roof", "A", "total"],
    'A_Calc_Wall_1': ["envl" ,"ext_wall", "A", "total"],
    #'A_Calc_Wall_2': ["envl" ,"ext_wall", "A", "total"],
    #'A_Calc_Wall_3': ["envl" ,"ext_wall", "A", "total"],
    'A_Calc_Floor_1': ["envl" ,"floor", "A", "total"],
    #'A_Calc_Floor_2': ["envl" ,"floor", "A", "total"],
    'A_Calc_Window_1': ["envl" ,"window", "A", "total"],
    #'A_Calc_Window_2': ["envl" ,"window", "A", "total"],
    #'A_Calc_Door_1': ["envl" ,"door", "A", "total"], # door area is added later in IWU_HINZ_VALUE_MAP
    'A_Calc_Window_Horizontal': ["envl" ,"window", "A", "orientation","horizontal"],
    'A_Calc_Window_East': ["envl" ,"window", "A","orientation","east"],
    'A_Calc_Window_South': ["envl" ,"window", "A","orientation","south"],
    'A_Calc_Window_West': ["envl" ,"window", "A","orientation","west"],
    'A_Calc_Window_North': ["envl" ,"window", "A","orientation","north"],

    'U_Roof_1': ["envl" ,"roof", "U"],
    #'U_Roof_2': ["roof", "U"],
    'U_Wall_1': ["envl" ,"ext_wall", "U"],
    #'U_Wall_2': ["ext_wall", "U"],
    #'U_Wall_3': ["ext_wall", "U"],
    'U_Floor_1': ["envl" ,"floor", "U"],
    #'U_Floor_2':  ["floor", "U"],
    'U_Window_1':  ["envl" ,"window", "U"],
    #'U_Window_2': ["window", "U"],
    'U_Door_1': ["envl" ,"door", "U"],
    'g_gl_n_Window_1': ["envl" ,"window", "g"],
    #'g_gl_n_Window_2': ["window", "g"],
}

TABULA_RETROFIT_KEY_MAP = {
    'Code_BuildingVariant': ['name'],
    'delta_U_ThermalBridging_Refurbished': ['U_TB'],
    'd_Insulation_Measure_Roof_1':  ["envl" ,"roof", "d"],
    'd_Insulation_Measure_Wall_1': ["envl" ,"ext_wall", "d"],
    'd_Insulation_Measure_Floor_1': ["envl" ,"floor", "d"],
    'g_gl_n_Measure_Window_1' : ["envl" ,"window", "g"],
    'U_Actual_Roof_1': ["envl" ,"roof", "U"],
    'U_Actual_Wall_1': ["envl" ,"ext_wall", "U"],
    'U_Actual_Floor_1': ["envl" ,"floor", "U"],
    'U_Actual_Window_1': ["envl" ,"window", "U"],
    'U_Actual_Door_1': ["envl" ,"door", "U"],
}

# Per-element fallback: applied when the element's _1 area is 0 or missing
TABULA_FALLBACK_TRIGGER = {
    "roof":   "A_Calc_Roof_1",
    "wall":   "A_Calc_Wall_1",
    "floor":  "A_Calc_Floor_1",
    "window": "A_Calc_Window_1",
}

TABULA_KEY_MAP_FALLBACK = {
    "roof": {
        'A_Calc_Roof_2': ["envl", "roof", "A", "total"],
        'U_Roof_2':      ["envl", "roof", "U"],
    },
    "wall": {
        'A_Calc_Wall_2': ["envl", "ext_wall", "A", "total"],
        'U_Wall_2':      ["envl", "ext_wall", "U"],
    },
    "floor": {
        'A_Calc_Floor_2': ["envl", "floor", "A", "total"],
        'U_Floor_2':      ["envl", "floor", "U"],
    },
    "window": {
        'A_Calc_Window_2': ["envl", "window", "A", "total"],
        'U_Window_2':      ["envl", "window", "U"],
        'g_gl_n_Window_2': ["envl", "window", "g"],
    },
}

TABULA_RETROFIT_KEY_MAP_FALLBACK = {
    "roof": {
        'd_Insulation_Measure_Roof_2': ["envl", "roof", "d"],
        'U_Actual_Roof_2':             ["envl", "roof", "U"],
    },
    "wall": {
        'd_Insulation_Measure_Wall_2': ["envl", "ext_wall", "d"],
        'U_Actual_Wall_2':             ["envl", "ext_wall", "U"],
    },
    "floor": {
        'd_Insulation_Measure_Floor_2': ["envl", "floor", "d"],
        'U_Actual_Floor_2':             ["envl", "floor", "U"],
    },
    "window": {
        'g_gl_n_Measure_Window_2': ["envl", "window", "g"],
        'U_Actual_Window_2':       ["envl", "window", "U"],
    },
}

TABULA_CONSTRUCTION_YEAR_CLASS = {
    "A": range(1000,1860),
    "B": range(1860,1919),
    "C": range(1919,1949),
    "D": range(1949,1958),
    "E": range(1958,1969),
    "F": range(1969,1979),
    "G": range(1979,1984),
    "H": range(1984,1995),
    "I": range(1995,2002),
    "J": range(2002,2010),
    "K": range(2010,2016),
    "L": range(2016,2100)
}

IWU_TYPE_TRANSLATION_MAP = {
    "EFH": "SFH",
    "RH": "TH",
    "MFH": "MFH",
    "GMH": "AB",
}

ORDER_BUIlDING_SIZES = ["AB", "MFH", "TH", "SFH"]

PROCESSING_VALUE_MAP = { # TODO: only guesses, check needed!
    "h_storey": 2.75 # for calculating number of floors with LoD2 data height
}

ZENSUS_VALUE_MAP = { # TODO: Zensus data need to be verified
    "area_av_hu": 80 # average area per housing unit in square meter
}

DIN_NORM_VALUE_MAP_GEN = {
    "delta_temp_EMS": 0,
    "f_adapt": 1,
    "q_el_b": 63,  # Wh/(m²·d), DIN-TS 18599-10:2025-10 Table 5, residential buildings
}

DIN_NORM_VALUE_MAP_HEAT = {
    "t_op_day": 17,
    "net_type": "IIa",
    "n": 1.3,
    "storage_zone": "unheated",
    "generator_zone": "unheated",
    "storage": False
}

DIN_NORM_VALUE_MAP_HEAT_CONSTR = {
    "old": {
        "delta_temp_ce": 1.5,
        "f_hydr": 1.06,
        "temp_S": 70,
        "temp_R": 55,
    },
    "new": {
        "delta_temp_ce": 1.0,
        "f_hydr": 1.02,
        "temp_S": 55,
        "temp_R": 45,
    }
}

DIN_NORM_VALUE_MAP_HOT_WATER = {
    "circulation": "with_c",
    "generator_zone": "unheated",
    "storage_zone": "unheated",
    "net_type": 2,
    "nu_s": 0.95
}

DIN_NORM_TABLE_MAP = {
    "F_X":{
        "ext": 1,
        "unheated": 0.8
    },
    "F_f": {
        "horizontal": 1.0,       # flat/low-pitch surface (inclination <= threshold), e.g. flat roof, roof window
        "vertical": 0.5,         # vertical or steep surface (inclination > threshold), e.g. walls, windows, door
        "ground": 0.0,           # ground-contact surface, e.g. floor slab
        "inclination_threshold": 45.0  # degrees from horizontal; at or below this value use "horizontal" F_f
    },
    "f_incl": {
        # DIN-TS 18599-2:2025-10 Table 7 (f_neig,j): inclination correction factor for tilted transparent elements
        # key: inclination in degrees from horizontal; intermediate angles: linear interpolation
        "double": {0: 1.25, 15: 1.22, 30: 1.19, 45: 1.15, 60: 1.13, 75: 1.08, 90: 1.00},  # Zweifachverglasung
        "triple": {0: 1.20, 15: 1.16, 30: 1.13, 45: 1.07, 60: 1.05, 75: 1.02, 90: 1.00},  # Dreifachverglasung
    },
    "n_50": {
        "Ia": 2,
        "Ib": 1,
        "II": 4,
        "III": 6,
        "IV": 10
    },
    "q_50": {
        "Ia": 3,
        "Ib": 2,
        "II": 6,
        "III": 9,
        "IV": 15
    },
    "q_I":{
        "SFH": 45,
        "MFH": 90
    },
    "h":{
        "c": {
            "IIa":{
                "c1": 30,
                "c2": 0.17,
                "c3": 1.05,
                "c5": 0.008,
                "c6": 1.12,
                "c7": 0.3,
                "c8": 1.11
            }
        },
        "U": {
            "insulated":{
                1996: {
                "D": 0.2,
                "V": 0.255,
                "C": 0.255
                },
                1995: {
                    "D": 0.2,
                    "V": 0.3,
                    "C": 0.4
                },
                1979: {
                    "D": 0.4,
                    "V": 0.4,
                    "C": 0.4
                },
            },
            "uninsulated":{
                200: {
                "D": 1,
                "V": 1,
                "C": 1
                },
                500: {
                    "D": 2,
                    "V": 2,
                    "C": 2
                },
                501: {
                    "D": 2,
                    "V": 2,
                    "C": 2
                },
            },
        }
    },
    "w":{
        "c": {
            2:{
                "c2" : 0.035,
                "c3" : 1.50,
                "c5" : 0.36,
                "c6" : 0.58,
                "c8" : 0.09,
                "c9" : 1.00
            },
        },
        "U": {
            "insulated":{
                1996: {
                "D": 0.2,
                "V": 0.255,
                "C": 0.255
                },
                1995: {
                    "D": 0.2,
                    "V": 0.3,
                    "C": 0.4
                },
                1979: {
                    "D": 0.4,
                    "V": 0.4,
                    "C": 0.4
                },
            },
            "uninsulated":{
                200: {
                "D": 1,
                "V": 1,
                "C": 1
                },
                500: {
                    "D": 2,
                    "V": 2,
                    "C": 2
                },
                501: {
                    "D": 2,
                    "V": 2,
                    "C": 2
                },
            },
        }
    }
}

IWU_HINZ_VALUE_MAP = {
    "roof_window": {
        "av":{
            "SFH": 1.06,
            "MFH": 1.04,
        },
        "share":{
            "SFH": 0.036551724137931035, # 1.06/29
            "MFH": 0.02, # 1.02/51
        },
    },
    "window":{
        "av":{
            "SFH": 2.00,
            "MFH": 2.83,
        }
    },
    "door":{
        "SFH": 2.79,
        "MFH": 3.65
    }
}

SELECTION_NONE = {
    "envl": {"roof": False, "ext_wall": False, "basem_wall": False,
             "floor": False, "window": False, "roof_window": False, "door": False},
    "other": {"h_peri": False, "hydr": False, "archi": False, "scaff": False, "cons": False}
}

SELECTION_ALL = {
    "envl": {"roof": True, "ext_wall": True, "basem_wall": True,
             "floor": True, "window": True, "roof_window": True, "door": True},
    "other": {"h_peri": True, "hydr": True, "archi": True, "scaff": True, "cons": True}
}