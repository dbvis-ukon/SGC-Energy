import os

from app.config.base_paths import DEBUG_MODEL_EXPORT_PATH
from app.config.debug_flags import DEBUG_PRINT_CLEAN
from app.data_models.input_grid_model import InputGridNetwork, NetworkParams, InputUserNetwork
from app.data_models.output_models import CleanNetworkOutput
from app.data_models.processing_types import ClusterRetrofitCostFunctionMap
from app.data_models.retrofit_model import RetrofitRawCostFunction
from app.opt_solver.network_math_model.solution_logger import log_network_input
from app.opt_solver.network_math_model.solution_strategies import solve_current_network_two_phase
from app.opt_solver.network_math_model.solve_network import solve_current_network
from app.postprocessing.network_output import build_clean_network_output


def solve_and_clean_network(
        net: InputGridNetwork,
        param: NetworkParams,
        cluster_cost_functions: ClusterRetrofitCostFunctionMap,
        retrofit_costs: list[RetrofitRawCostFunction],
        source_to_transformer: dict[int, int],
        pr_model_e: bool = False,
        pr_model_dh: bool = False,
        pw_retrofit: bool = True,
        hp_cost_mode: str = 'linear',
        export_model_to_gms: bool = False,
        ifs: bool = False,
        max_iter: int = 1,
        user_input: InputUserNetwork | None = None,
        save_solution: bool = False,
        full_model_benchmark: bool = False,
        full_model_time_limit: float = 1800,

) -> CleanNetworkOutput:
    if save_solution:
        log_network_input(net)

    if ifs:
        net_sol = solve_current_network_two_phase(
            net=net, param=param,
            pw_retrofit=pw_retrofit,
            hp_cost_mode=hp_cost_mode,
            max_iter=max_iter,
            user_input=user_input,
            source_to_transformer=source_to_transformer,
            save_solution=save_solution,
            full_model_benchmark=full_model_benchmark,
            full_model_time_limit=full_model_time_limit,
            export_model_to_gms=export_model_to_gms,
        )
    else:
        net_sol = solve_current_network(
            net=net, param=param,
            pr_model_e=pr_model_e, pr_model_dh=pr_model_dh,
            pw_retrofit=pw_retrofit, hp_cost_mode=hp_cost_mode,
            export_model_to_gms=export_model_to_gms,
            user_input=user_input,
            source_to_transformer=source_to_transformer,
            save_solution=save_solution,
        )
    result = build_clean_network_output(
        net_sol=net_sol,
        net_input=net,
        cluster_cost_functions=cluster_cost_functions,
        retrofit_costs=retrofit_costs,
        source_to_transformer=source_to_transformer,
        param=param,
        hp_cost_mode=hp_cost_mode,
        user_input=user_input,
    )

    if DEBUG_PRINT_CLEAN:
        os.makedirs(DEBUG_MODEL_EXPORT_PATH, exist_ok=True)
        with open(DEBUG_MODEL_EXPORT_PATH / 'clean_network_debug.json', 'w') as _f:
            _f.write(result.model_dump_json(indent=2))

    return result
