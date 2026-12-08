DIN_NORM_VALUE_MAP_GEN = {
    "delta_temp_EMS": 0,
    "f_adapt": 1,
    "q_el_b": 63,  # Wh/(m²·d), DIN-TS 18599-10:2025-10 Tab. 5, residential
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
        "horizontal": 1.0,  # inclination <= threshold, e.g. flat roof
        "vertical": 0.5,  # inclination > threshold, e.g. walls, windows
        "ground": 0.0,  # ground contact, e.g. floor slab
        "inclination_threshold": 45.0  # degrees from horizontal
    },
    "f_incl": {
        # DIN-TS 18599-2:2025-10 Tab. 7; key: tilt in degrees, interpolate linearly
        "double": {0: 1.25, 15: 1.22, 30: 1.19, 45: 1.15, 60: 1.13, 75: 1.08, 90: 1.00},
        "triple": {0: 1.20, 15: 1.16, 30: 1.13, 45: 1.07, 60: 1.05, 75: 1.02, 90: 1.00},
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
