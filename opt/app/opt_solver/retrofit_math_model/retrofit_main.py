from app.data_models.retrofit_model import InputHouseData, RetrofitRawCostFunction, RetrofitCostsUserParameters
from app.data_models.output_models import CleanRetrofitCostType, RetrofitStateSummary, RetrofitMeasureSummary, RetrofitInstallCosts
from app.opt_solver.retrofit_math_model.parameter_values.default_param_retrofit import get_retrofit_param
from app.opt_solver.retrofit_math_model.retrofit_costs import *
from app.data_provider.caching.cache_helper import validate_cache, save_cache_hash, read_cached_files, \
    write_cached_files
from app.config.base_paths import RAW_DATA_PATH

# Cache file names
CACHE_NAME = "retrofit_costs_data"
FILE_NAME_RETROFIT_COSTS_DATA = "retrofit_costs"

def calculate_single_retrofit_measure(
        house_input: InputHouseData,
        measure_input: RetrofitData,
        print_fig: bool = False,
        user_params: RetrofitCostsUserParameters | None = None,
) -> RetrofitRawCostFunction:
    print(house_input.id)

    rparam, mparam, sparam, cparam = get_retrofit_param()
    if user_params is not None:
        cparam = cparam.model_copy(update={
            "i_con": user_params.i_con,
            "i_loc": user_params.i_loc,
            "acc": user_params.acc,
            "price_heat": user_params.price_heat,
            "price_el": user_params.price_el,
            "cop": user_params.cop,
        })

    rfcdata = calculate_eff_costs(house_input, measure_input, rparam, mparam, sparam, cparam)

    return build_raw_cost_func(rfcdata, print_fig=print_fig)

def calculate_all_retrofit_measures(
    input_houses: list[InputHouseData],
    retrofit_measures: list[RetrofitData],
    print_fig: bool = False
) -> list[RetrofitRawCostFunction]:
    retrofit_lookup: dict[int, RetrofitData] = {r.id: r for r in retrofit_measures}
    return [
        calculate_single_retrofit_measure(house, retrofit_lookup[house.id], print_fig=print_fig)
        for house in input_houses
        if house.id in retrofit_lookup
    ]

def convert_to_measure_summary(src: RetrofitCostFunctionFullType, **overrides) -> RetrofitMeasureSummary:
    d = src.model_dump()
    d.update(overrides)
    return RetrofitMeasureSummary(**{k: d[k] for k in RetrofitMeasureSummary.model_fields})

def convert_to_clean_retrofit_cost(raw: RetrofitRawCostFunction) -> CleanRetrofitCostType:
    old_src = raw.raw.old
    return CleanRetrofitCostType(
        id=raw.id,
        name=raw.name,
        old=RetrofitStateSummary(
            Q_outg_year=old_src.Q_outg_year,
            Q_outg_year_per_sqm=old_src.Q_outg_year_per_sqm,
            Phi_h_max=old_src.Phi_h_max,
            Q_el_b_year=raw.Q_el_b_year,
            Q_el_b_year_per_sqm=raw.Q_el_b_year_per_sqm,
            hp_install_phi_costs=old_src.hp_install_phi_costs,
            hp_install_phi_costs_per_sqm=old_src.hp_install_phi_costs_per_sqm,
            energy_costs_year_dh=old_src.energy_costs_year_dh,
            energy_costs_year_hp=old_src.energy_costs_year_hp,
        ),
        new=convert_to_measure_summary(
            raw.new,
            costs_total_cumulative_no_fix=raw.new.costs_total - raw.raw.fix.costs_total,
            amortization_cumulative_no_fix_dh=(
                (raw.new.costs_total - raw.raw.fix.costs_total) / raw.new.savings_energy_costs_year_dh
                if raw.new.savings_energy_costs_year_dh else 0.0
            ),
            amortization_cumulative_no_fix_hp=(
                (raw.new.costs_total - raw.raw.fix.costs_total) / raw.new.savings_energy_costs_year_hp
                if raw.new.savings_energy_costs_year_hp else 0.0
            ),
        ),
        envl=EnvelopeBase[RetrofitMeasureSummary](
            roof=convert_to_measure_summary(raw.raw.roof),
            ext_wall=convert_to_measure_summary(raw.raw.ext_wall),
            basem_wall=convert_to_measure_summary(raw.raw.basem_wall),
            floor=convert_to_measure_summary(raw.raw.floor),
            window=convert_to_measure_summary(raw.raw.window),
            roof_window=convert_to_measure_summary(raw.raw.roof_window),
            door=convert_to_measure_summary(raw.raw.door),
        ),
        heating=convert_to_measure_summary(raw.raw.heating),
        fix=convert_to_measure_summary(raw.raw.fix),
        install_costs=RetrofitInstallCosts(
            dh_install=raw.dh_install.costs if raw.dh_install is not None else None,
            dh_connect=raw.dh_connect.costs if raw.dh_connect is not None else None,
            hp_install=raw.hp_install.costs if raw.hp_install is not None else None,
        ),
    )

def load_all_retrofit_costs(
    input_houses: list[InputHouseData],
    retrofit_measures: list[RetrofitData],
    print_fig: bool = False
) -> list[RetrofitRawCostFunction]:
    raw_file_names: list[Path] = []
    cache_file_names: list[str] = [FILE_NAME_RETROFIT_COSTS_DATA]

    is_valid, new_hash, new_meta = validate_cache(CACHE_NAME, RAW_DATA_PATH, raw_file_names, cache_file_names)
    if is_valid:
        cached_data = read_cached_files(cache_file_names)
        curr_retrofit_costs: list[RetrofitRawCostFunction] = [RetrofitRawCostFunction(**item) for item in cached_data[FILE_NAME_RETROFIT_COSTS_DATA]]
    else:
        curr_retrofit_costs = calculate_all_retrofit_measures(input_houses, retrofit_measures, print_fig=print_fig)
        write_cached_files({
            FILE_NAME_RETROFIT_COSTS_DATA: [item.model_dump() for item in curr_retrofit_costs],
        })
        save_cache_hash(CACHE_NAME, new_hash, new_meta)

    return curr_retrofit_costs
