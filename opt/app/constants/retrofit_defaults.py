from app.data_models.retrofit_model import RetrofitParameters, MonthsData, Months, RetrofitCostsParameters, \
    RetrofitCostsUserParameters, MeasureType, InsulationLayer, RetrofitCostsParametersABType, MeasureCatalog
from app.data_models.back_end_model_data import MeasureSpec
from app.constants.climate import SOLAR_DATA_P, MONTHS_P
from app.constants.network_defaults import NETWORK_PARAMS

PROCESSING_VALUE_MAP = {
    "h_storey": 2.75,  # TODO: assumed floor-to-floor height, no source
    "h_storey_offset": 0.0,  # TODO: subtracted from eave height (plinth, parapet); 0 = no offset
    "flat_roof_inclination_threshold": 10.0,  # degrees; below -> horizontal bucket, flat part
    "storage_age_min": 1995,  # TODO: assumed; DHW storages are replaced over time
}

ZENSUS_VALUE_MAP = { # TODO: Zensus data need to be verified
    "area_av_hu": 80 # average area per housing unit in square meter
}

# Costs per m^2 over thickness in cm; shared where the source does not distinguish.
COSTS_ROOF_PITCHED = RetrofitCostsParametersABType(a=2.77, b=151.01, regr="lin")
COSTS_ROOF_FLAT = RetrofitCostsParametersABType(a=4.11, b=104.14, regr="lin")

COSTS_CEILING_ACCESSIBLE = RetrofitCostsParametersABType(a=1.78, b=28.03, regr="lin")
COSTS_CEILING_NONACCESSIBLE = RetrofitCostsParametersABType(a=1.06, b=3.72, regr="lin")

COSTS_WALL_EXT = RetrofitCostsParametersABType(a=2.81, b=96.88, regr="lin")
COSTS_WALL_CAVITY = RetrofitCostsParametersABType(a=1.6459, b=10.369, regr="lin")
COSTS_WALL_INT = RetrofitCostsParametersABType(a=1.25, b=30.75, regr="lin")

COSTS_FLOOR_TOP_SCREED = RetrofitCostsParametersABType(a=1.04, b=50.17, regr="lin")  # Ecoconsult Lambrecht Jungmann
COSTS_FLOOR_TOP_BOARDS = RetrofitCostsParametersABType(a=1.6207, b=8.9629, regr="lin")
COSTS_FLOOR_BELOW = RetrofitCostsParametersABType(a=1.2463, b=30.754, regr="lin")
COSTS_FLOOR_BELOW_CLAD = RetrofitCostsParametersABType(a=1.547, b=54.25, regr="lin")

# Costs per m^2 of openings
COSTS_WINDOW_2WSV = RetrofitCostsParametersABType(a=413.44, b=-0.231, regr="exp")
COSTS_WINDOW_3WSV = RetrofitCostsParametersABType(a=472.33, b=-0.222, regr="exp")
COSTS_WINDOW_PH = RetrofitCostsParametersABType(a=658.86, b=-0.257, regr="exp")
COSTS_ROOF_WINDOW = {
    "SFH": RetrofitCostsParametersABType(a=0, b=1349, regr="lin"),  # 1430 / 1.06 IWU Hinz 2015
    "MFH": RetrofitCostsParametersABType(a=0, b=1380, regr="lin"),  # 1435 / 1.04 IWU Hinz 2015
}
COSTS_DOOR = {
    "SFH": RetrofitCostsParametersABType(a=0, b=1433, regr="lin"),
    "MFH": RetrofitCostsParametersABType(a=0, b=1222, regr="lin"),
}

# Measure types of envelope elements by spec.
ENVELOPE_MEASURES = MeasureCatalog(
    roof={
        "rafter_and_extra_layer": MeasureType(
            layers=[InsulationLayer(lam=0.0493, d_max=0.12),  # WLS 035 with ~15 % rafters
                    InsulationLayer(lam=0.038)],  # WLS 035 with ~3 % battens
            replace=True,
            d_max=0.30,
            costs=COSTS_ROOF_PITCHED,
        ),
        "i_joists": MeasureType(
            layers=[InsulationLayer(lam=0.0392)],  # WLS 035 with ~4.4 % I-joists
            replace=True,
            d_max=0.40,
            costs=COSTS_ROOF_PITCHED,
        ),
        "warm_roof": MeasureType(
            layers=[InsulationLayer(lam=0.035)],
            replace=False,
            d_max=0.40,
            costs=COSTS_ROOF_FLAT,
        ),
        "warm_roof_replace": MeasureType(
            layers=[InsulationLayer(lam=0.035)],
            replace=True,
            removal_variant=True,
            d_max=0.40,
            costs=COSTS_ROOF_FLAT,
        ),
    },
    ceiling={
        "accessible": MeasureType(
            layers=[InsulationLayer(lam=0.035)],
            replace=False,
            d_max=0.30,
            costs=COSTS_CEILING_ACCESSIBLE,
        ),
        "nonaccessible": MeasureType(
            layers=[InsulationLayer(lam=0.035)],
            replace=False,
            d_max=0.30,
            costs=COSTS_CEILING_NONACCESSIBLE,
        ),
        "accessible_replace": MeasureType(
            layers=[InsulationLayer(lam=0.035)],
            replace=True,
            removal_variant=True,
            d_max=0.30,
            costs=COSTS_CEILING_ACCESSIBLE,
        ),
    },
    ext_wall={
        "etics": MeasureType(
            layers=[InsulationLayer(lam=0.035)],
            r_cladding=0.01875,  # exterior plaster
            replace=False,
            heritage_alt="interior",
            d_max=0.30,
            costs=COSTS_WALL_EXT,
        ),
        # also strips outer leaf + core of cavity walls; removed layers are in r_removable
        "etics_replace": MeasureType(
            layers=[InsulationLayer(lam=0.035)],
            r_cladding=0.01875,  # exterior plaster
            replace=True,
            removal_variant=True,
            heritage_alt="interior",
            d_max=0.30,
            costs=COSTS_WALL_EXT,
        ),
        "cavity_fill": MeasureType(
            layers=[InsulationLayer(lam=0.045)],  # blown-in granulate
            replace=True,  # fills the air gap
            d_max=0.10,
            costs=COSTS_WALL_CAVITY,
        ),
        "interior": MeasureType(
            layers=[InsulationLayer(lam=0.035)],
            r_cladding=0.06,  # airtight interior lining
            replace=False,
            d_max=0.08,  # moisture limit
            costs=COSTS_WALL_INT,
        ),
    },
    basem_wall={
        "interior": MeasureType(
            layers=[InsulationLayer(lam=0.035)],
            replace=False,
            d_max=0.12,  # assumed
            costs=COSTS_WALL_INT,
        ),
    },
    # TODO: perimeter insulation (exterior, XPS) once a cost source exists
    ground_wall={
        "interior": MeasureType(
            layers=[InsulationLayer(lam=0.035)],
            replace=False,
            d_max=0.12,  # assumed
            costs=COSTS_WALL_INT,
        ),
    },
    floor={
        "top_screed": MeasureType(
            layers=[InsulationLayer(lam=0.035)],
            replace=True,  # old floor build-up incl. impact sound insulation removed
            d_max=0.20,  # limited by ground floor room height
            costs=COSTS_FLOOR_TOP_SCREED,
        ),
        "top_floorboards": MeasureType(
            layers=[InsulationLayer(lam=0.0493)],  # WLS 035 with ~15 % joists
            replace=True,  # old infill between joists removed
            d_max=0.10,  # joist height
            costs=COSTS_FLOOR_TOP_BOARDS,
        ),
    },
    cellar_ceiling={
        "top_screed": MeasureType(
            layers=[InsulationLayer(lam=0.035)],
            replace=True,  # old floor build-up incl. impact sound insulation removed
            d_max=0.20,  # limited by ground floor room height
            costs=COSTS_FLOOR_TOP_SCREED,
        ),
        "top_floorboards": MeasureType(
            layers=[InsulationLayer(lam=0.0493)],  # WLS 035 with ~15 % joists
            replace=True,  # old infill between joists removed
            d_max=0.10,  # joist height
            costs=COSTS_FLOOR_TOP_BOARDS,
        ),
        "below": MeasureType(
            layers=[InsulationLayer(lam=0.035)],
            replace=False,
            d_max=0.25,  # limited by cellar height
            costs=COSTS_FLOOR_BELOW,
        ),
        "below_clad": MeasureType(
            layers=[InsulationLayer(lam=0.035)],
            r_cladding=0.05,  # gypsum board 12.5 mm
            replace=False,
            d_max=0.25,  # limited by cellar height
            costs=COSTS_FLOOR_BELOW_CLAD,
        ),
    },
    # U_w and g from TABULA measure codes 2p-LowE-arg, 3p-LowE-arg, 3pInsulatedFrame
    window={
        "2wsv": MeasureType(U=1.3, g=0.6, replace=True, costs=COSTS_WINDOW_2WSV),
        "3wsv": MeasureType(U=1.1, g=0.5, replace=True, costs=COSTS_WINDOW_3WSV),
        "ph": MeasureType(U=0.8, g=0.5, replace=True, heritage_alt="3wsv", costs=COSTS_WINDOW_PH),
    },
    # no TABULA data: window values, roof window costs
    roof_window={
        "2wsv": MeasureType(U=1.3, g=0.6, replace=True, costs=COSTS_ROOF_WINDOW),
        "3wsv": MeasureType(U=1.1, g=0.5, replace=True, costs=COSTS_ROOF_WINDOW),
        "ph": MeasureType(U=0.8, g=0.5, replace=True, heritage_alt="3wsv", costs=COSTS_ROOF_WINDOW),
    },
    door={
        "insulated": MeasureType(U=1.3, replace=True, costs=COSTS_DOOR),
        "insulated_ph": MeasureType(U=0.8, replace=True, costs=COSTS_DOOR),
    },
)

# Roof measures fitting each roof form; the first one replaces a non-fitting measure.
ROOF_MEASURES_BY_FORM: dict[str, tuple[MeasureSpec, ...]] = {
    "FR": ("warm_roof", "warm_roof_replace"),
    "TR": ("rafter_and_extra_layer", "i_joists"),
}

RCOSTS_PARAM = {
    "i_con_2015": 78.3,
    "i_con_2009_q1": 70.1,
    "i_con": 140.3,
    "i_loc": 1.0,
    "acc": 0.15,
    "price_heat": NETWORK_PARAMS["costs"]["heat"],
    "price_el": NETWORK_PARAMS["costs"]["elec"],
    "cop": NETWORK_PARAMS["cop"],
    "dh_install_phi": {
        "a": 2071,
        "b": 0.38,
        "regr": "exp",
    },
    "hp_install_phi": {
        "a": 4708,
        "b": 0.73,
        "regr": "exp",
    },
    "other": {
        "h_peri": {
            "a": 673.94,
            "b": -0.533,
            "regr": "exp"
        },
        "archi": {
            "a": 733.23,
            "b": -0.599,
            "regr": "exp"
        },
        "cons": {
            "a": 14.617,
            "b": -0.339,
            "regr": "exp"
        },
        "scaff": {
            "a": 75.638,
            "b": -0.32,
            "regr": "exp"
        },
        "hydr": {
            "a": 0,
            "b": 4.69, # price index 2015/2004 (78.3/60.9) * hydr. balancing 3.65 (Optimus 2005)
            "regr": "lin"
        },
    }
}

RETROFIT_PARAM = {
    'F_X': 0.8,
    'c_pa_vol': 0.34,
    "n_use": 0.5,
    "n_win_min": 0.1,
    "t_use": 24,
    'e': 0.07,
    'f_ATD': 1,
    'temp_i_h_targ': 20,
    'delta_temp_iRH': 4,

    'R_se': 0.04,
    'alpha': 0.6, # DIN V 18599-2 Tab. 9
    'h_r': 4.5, # 4.5 DIN V 18599-2 Eq. 119; 4.0 EnEV Annex 1 Tab. 3
    'delta_temp_er': 10,
    'F_g': 0.7,
    'F_W': 0.9,
    'F_S': 0.9,
    'F_V': 1,
    'C_eff_light': 50,
    "a_0": 1,
    "tau_0": 16,
    "temp_w_av": 57.5,
    "temp_s_av": 55,
    "temp_C": 10,
    "f_con": 1.2,
    "f_tap": 1.0,
    "temp_w_u": 13,
    "temp_RH_lim": 10,
    "temp_e_min": -12,
    "temp_i_h_min": 20,
    "beta_h_lim": 0.05,
    "d_op_a":365,
    "f_L_WE": 0,
    "temp_i_heated": 20,
    "temp_i_unheated": 13}

def get_retrofit_param() -> tuple[RetrofitParameters,MonthsData,Months,RetrofitCostsParameters]:
    return (RetrofitParameters(**RETROFIT_PARAM),MonthsData(**MONTHS_P),
            Months(**SOLAR_DATA_P),RetrofitCostsParameters(**RCOSTS_PARAM))

DEFAULT_USER_PARAMETERS = RetrofitCostsUserParameters(
    i_con=RCOSTS_PARAM["i_con"],
    i_loc=RCOSTS_PARAM["i_loc"],
    acc=RCOSTS_PARAM["acc"],
    price_heat=RCOSTS_PARAM["price_heat"],
    price_el=RCOSTS_PARAM["price_el"],
    cop=RCOSTS_PARAM["cop"],
    beta_hp=NETWORK_PARAMS["beta"]["hp"],
    beta_dh_install=NETWORK_PARAMS["beta"]["dh_install"],
    beta_dh_connect=NETWORK_PARAMS["beta"]["pipe"],
    f_om_hp=NETWORK_PARAMS["f_OM"]["hp"],
    f_om_dh_install=NETWORK_PARAMS["f_OM"]["dh_install"],
    f_om_dh_connect=NETWORK_PARAMS["f_OM"]["pipe"],
    delta=NETWORK_PARAMS["delta"],
)
