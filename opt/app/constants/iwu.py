ORDER_BUILDING_SIZES = ["AB", "MFH", "TH", "SFH"]

# Source: Hinz (IWU 2015), Kosten energierelevanter Bau- und Anlagenteile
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
