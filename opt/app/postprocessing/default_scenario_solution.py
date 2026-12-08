from pathlib import Path
from typing import Callable

from app.config.base_paths import RAW_DATA_PATH
from app.data_models.input_grid_model import InputGridNetwork, InputUserNetwork, NetworkParams
from app.data_models.output_models import CleanNetworkOutput, HeatTechnologyType
from app.data_models.process_model import PrecomputedScenario
from app.data_models.retrofit_model import RetrofitRawCostFunction
from app.caching.cache_helper import validate_cache, read_cached_files, write_cached_files, \
    save_cache_hash
from app.data_models.processing_types import ClusterRetrofitCostFunctionMap
from app.helper.helper_functions import sanitize_floats
from app.constants.network_defaults import DEFAULT_NETWORK_PARAMS
from app.postprocessing.solve_and_clean import solve_and_clean_network

CACHE_NAME = "scenario_data"

# The one definition of the fixed scenarios. Used by the backend pipeline (stored defaults) and by the scenario
# route (fresh solve with user params), so both always solve the same scenario.
PRECOMPUTED_SCENARIOS: dict[PrecomputedScenario, InputUserNetwork | None] = {
    "optimal": None,
    "hp": InputUserNetwork(t=HeatTechnologyType(hp=1, dh=0)),
    "dh": InputUserNetwork(t=HeatTechnologyType(hp=0, dh=1)),
    "mixed": InputUserNetwork(t=HeatTechnologyType(hp=0.3, dh=0.7)),
}


# Solve one fixed scenario. With the defaults this is exactly the stored solution, the route passes user params.
def solve_fixed_scenario(
        scenario: PrecomputedScenario,
        net: InputGridNetwork | None,
        cluster_cost_functions: ClusterRetrofitCostFunctionMap | None,
        retrofit_costs: list[RetrofitRawCostFunction],
        source_to_transformer: dict[int, int],
        param: NetworkParams = DEFAULT_NETWORK_PARAMS,
        ifs: bool = False,
        save_solution: bool = False,
) -> CleanNetworkOutput:
    solved_network = solve_and_clean_network(
        net=net,
        param=param,
        cluster_cost_functions=cluster_cost_functions,
        retrofit_costs=retrofit_costs,
        source_to_transformer=source_to_transformer,
        ifs=ifs,
        user_input=PRECOMPUTED_SCENARIOS[scenario],
        save_solution=save_solution,
    )
    return sanitize_floats(solved_network.model_dump())


# Cache file name of a precomputed scenario solution.
def _cache_file_name(scenario: PrecomputedScenario) -> str:
    return f"precomputed_solution_{scenario}"


# Solve all precomputed scenarios with default params, or load them from cache.
def get_precomputed_solutions(
        net: InputGridNetwork | None,
        cluster_cost_functions: ClusterRetrofitCostFunctionMap | None,
        retrofit_costs: list[RetrofitRawCostFunction],
        source_to_transformer: dict[int, int],
        report_progress: Callable[[str], None] = lambda _: None,
) -> dict[PrecomputedScenario, CleanNetworkOutput]:
    # collect file names for path resolution
    raw_file_names: list[Path] = []
    cache_file_names = {scenario: _cache_file_name(scenario) for scenario in PRECOMPUTED_SCENARIOS}

    # verify cache integrity and only load it when its valid
    is_valid, new_hash, new_meta = validate_cache(
        CACHE_NAME, RAW_DATA_PATH, raw_file_names, list(cache_file_names.values()))
    if is_valid:
        cached_data = read_cached_files(list(cache_file_names.values()))
        return {scenario: cached_data[file_name] for scenario, file_name in cache_file_names.items()}

    solutions: dict[PrecomputedScenario, CleanNetworkOutput] = {}
    for scenario in PRECOMPUTED_SCENARIOS:
        report_progress(f"calculate {scenario} scenario solution")
        solutions[scenario] = solve_fixed_scenario(
            scenario, net, cluster_cost_functions, retrofit_costs, source_to_transformer)

    # Store to cache
    write_cached_files({cache_file_names[scenario]: sol for scenario, sol in solutions.items()})

    # only after storing the newly processed file do we set the cache flag file for future runs
    save_cache_hash(CACHE_NAME, new_hash, new_meta)
    return solutions
