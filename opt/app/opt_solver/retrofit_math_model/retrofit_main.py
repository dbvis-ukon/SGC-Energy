import warnings
from pathlib import Path
from typing import Optional

from app.data_models.retrofit_model import InputHouseData, RetrofitRawCostFunction, RetrofitCostsUserParameters, \
    RetrofitData, RetrofitCostFunctionFullType, EnvelopeBase
from app.data_models.output_models import CleanRetrofitOutput,RetrofitStateSummary, RetrofitMeasureSummary, RetrofitInstallCosts, \
    HeatSupplyAnnualCosts, RetrofitAnnualCosts
from app.data_models.input_grid_model import NetworkParams
from app.helper.network_helper import service_connection_eur, annuity
from app.constants.retrofit_defaults import get_retrofit_param, ENVELOPE_MEASURES
from app.opt_solver.retrofit_math_model.retrofit_costs import calculate_eff_costs, build_raw_cost_func
from app.caching.cache_helper import validate_cache, save_cache_hash, read_cached_files, \
    write_cached_files
from app.config.base_paths import RAW_DATA_PATH

# Cache file names
CACHE_NAME = "retrofit_costs_data"
FILE_NAME_RETROFIT_COSTS_DATA = "retrofit_costs"

# Cap insulation thickness at the measure's d_max, warn if exceeded.
def _cap_insulation(measure_input: RetrofitData) -> RetrofitData:
    data = measure_input.model_dump()
    for e, el in data["envl"].items():
        for m in el["insulation"]:
            d_max = getattr(ENVELOPE_MEASURES, e)[m["spec"]].d_max
            if d_max is not None and m["d"] > d_max:
                warnings.warn(f"[Retrofit] {measure_input.id} {e} {m['spec']} d = {m['d']} m "
                              f"exceeds d_max = {d_max} m, capped")
                m["d"] = d_max
    return RetrofitData(**data)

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

    rfcdata = calculate_eff_costs(house_input, _cap_insulation(measure_input), rparam, mparam, sparam, cparam)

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

# Annual costs of one supply option from (investment, lifetime, O&M rate) parts (net).
def _supply_annual_costs(parts: list[tuple[float, float, float]], energy: float, delta: float) -> HeatSupplyAnnualCosts:
    capital = sum(invest * annuity(beta, delta) for invest, beta, _ in parts)
    om = sum(invest * f_om for invest, _, f_om in parts)
    return HeatSupplyAnnualCosts(capital=capital, om=om, energy=energy, total=capital + om + energy)

# Annual HP and DH costs for one building state, as in the scenario editor.
def _annual_costs(state: RetrofitCostFunctionFullType, user_params: RetrofitCostsUserParameters,
                  param: NetworkParams) -> RetrofitAnnualCosts:
    u = user_params
    return RetrofitAnnualCosts(
        hp=_supply_annual_costs([(state.hp_install_phi_costs, u.beta_hp, u.f_om_hp)],
                                state.energy_costs_year_hp, u.delta),
        dh=_supply_annual_costs([(state.dh_install_phi_costs, u.beta_dh_install, u.f_om_dh_install),
                                 (service_connection_eur(param), u.beta_dh_connect, u.f_om_dh_connect)],
                                state.energy_costs_year_dh, u.delta),
    )

# Old minus new annual costs per supply option and cost part.
def _annual_costs_savings(old: RetrofitAnnualCosts, new: RetrofitAnnualCosts) -> RetrofitAnnualCosts:
    return RetrofitAnnualCosts(**{
        s: HeatSupplyAnnualCosts(**{p: getattr(getattr(old, s), p) - getattr(getattr(new, s), p)
                                    for p in HeatSupplyAnnualCosts.model_fields})
        for s in RetrofitAnnualCosts.model_fields
    })

def convert_to_clean_retrofit_output(raw: RetrofitRawCostFunction, param: NetworkParams,
                                     user_params: RetrofitCostsUserParameters) -> CleanRetrofitOutput:
    old_src = raw.raw.old
    new_src = raw.new
    annual_old = _annual_costs(raw.raw.old, user_params, param)
    annual_new = _annual_costs(raw.new, user_params, param)
    return CleanRetrofitOutput(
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
            dh_install_phi_costs=old_src.dh_install_phi_costs,
            dh_install_phi_costs_per_sqm=old_src.dh_install_phi_costs_per_sqm,
            energy_costs_year_dh=old_src.energy_costs_year_dh,
            energy_costs_year_hp=old_src.energy_costs_year_hp,
        ),
        new=convert_to_measure_summary(
            new_src,
            costs_total_cumulative_no_fix=new_src.costs_total,
            amortization_cumulative_no_fix_dh=new_src.amortization_dh,
            amortization_cumulative_no_fix_hp=new_src.amortization_hp,
        ),
        envl=EnvelopeBase[Optional[RetrofitMeasureSummary]](**{
            e: convert_to_measure_summary(m) if (m := getattr(raw.raw, e)) is not None else None
            for e in EnvelopeBase.model_fields
        }),
        heating=convert_to_measure_summary(raw.raw.heating),
        fix=raw.fix_costs,
        costs_total_incl_fix=new_src.costs_total + raw.fix_costs.total,
        install_costs=RetrofitInstallCosts(
            dh_install=old_src.dh_install_phi_costs,
            dh_connect=service_connection_eur(param),
            hp_install=old_src.hp_install_phi_costs,
        ),
        annual_costs_old=annual_old,
        annual_costs_new=annual_new,
        annual_costs_savings=_annual_costs_savings(annual_old, annual_new),
        transmission=raw.transmission,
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
