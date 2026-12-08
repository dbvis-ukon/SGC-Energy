from typing import Callable

from app.api.outbound.database.db_queries import get_run, extract_plots, extract_buildings, extract_street_nodes, \
    extract_grid_nodes, extract_street_edges, extract_grid_edges, extract_building_map, extract_cable_types, \
    extract_tabula_data
from app.constants.network_defaults import DEFAULT_NETWORK_PARAMS
from app.data_models.back_end_model_data import BackendGridNetworkPayload, BackendCleanedPlotDataPayload, \
    BackendSimpleStreetPayload, BackendTabulaPayload
from app.data_models.process_model import ProcessingResponsePayload
from app.opt_solver.retrofit_math_model.retrofit_main import load_all_retrofit_costs
from app.postprocessing.default_scenario_solution import get_precomputed_solutions
from app.processing.energy_network.grid_processing import process_grid
from app.processing.energy_network.network_input import build_clean_network_input
from app.processing.retrofit.prepare_retrofit_data import load_input_retrofit_model
from app.processing.retrofit.tabula_house_builder import build_tabula_houses
from app.processing.street_network.processing_street_network import run_street_network_matching


# This is simply what runs when the backend tries to fill the DB, don't debug this stuff here, fetch the data from DB 
# and work with that somewhere else so the load functions stay like this
def process_backend_data(
        cleaned_plot_data: BackendCleanedPlotDataPayload,
        street_network_data: BackendSimpleStreetPayload,
        grid_network_data: BackendGridNetworkPayload,
        tabula_data: BackendTabulaPayload,
        report_progress: Callable[[str], None],
):
    # Caches are invalidated by the backend job route (processing_routes._run_job), so backend runs always
    # do a full re-compute. Calling this directly (e.g. __main__ below) keeps using the caches.

    # TODO: make it so grid_network_data is optional, so we don't need the confidential data!
    #  we can use the simplified street network and plant our own distributors and transformers with default cable types

    report_progress("prepare data")

    clean_plot_data, clean_building_data = cleaned_plot_data["plots"], cleaned_plot_data["buildings"]

    # JSON object keys are always strings, so the building_id keys of "map" come back as strings (e.g. "409")
    # instead of int - normalize once here so every downstream lookup with an int building_id actually matches.
    street_network_data["map"] = {int(k): v for k, v in street_network_data["map"].items()}

    cable_lookup = {cable["cable_id"]: cable for cable in grid_network_data["cables"]}  # create lookup

    report_progress("build tabula houses")

    # build default tabula houses
    tabula_houses, tabula_measures_usual, tabula_measures_advanced = build_tabula_houses(tabula_data)

    report_progress("load input retrofit model")

    # build individual buildings
    input_houses, retrofit_measures_usual, retrofit_measures_advanced, merged_buildings = load_input_retrofit_model(
        cleaned_plot_data,
        tabula_houses,
        tabula_measures_usual,
        tabula_measures_advanced,
    )

    report_progress("load retrofit costs")

    # compute retrofit costs before grid processing (needed for energy aggregation)
    retrofit_costs = load_all_retrofit_costs(input_houses, retrofit_measures_advanced)

    report_progress("build OPT grid network")

    # build network for optimization
    base_input_network, clusters, cluster_cost_functions, source_to_transformer, provider_reachability = process_grid(
        grid_network_data["nodes"],
        grid_network_data["edges"],
        cable_lookup,
        clean_plot_data,
        retrofit_costs,
        merged_buildings,
        input_houses,
    )

    report_progress("build clean network input")

    # build frontend-friendly baseline (pre-optimization) view of network and buildings
    clean_network_input = build_clean_network_input(
        base_input_network,
        clusters,
        clean_plot_data,
        merged_buildings,
        retrofit_costs,
        source_to_transformer,
        DEFAULT_NETWORK_PARAMS,
    )

    report_progress("matching street network")

    # match the energy network onto the simplified street network
    clean_street_network = run_street_network_matching(
        street_network_data,
        grid_network_data["nodes"],
        grid_network_data["edges"],
        base_input_network.vertices,
        base_input_network.edges,
        provider_reachability,
        clusters,
        clean_plot_data,
        merged_buildings,
    )

    # solve every non-custom scenario offered in the frontend
    precomputed_solutions = get_precomputed_solutions(
        net=base_input_network,
        cluster_cost_functions=cluster_cost_functions,
        retrofit_costs=retrofit_costs,
        source_to_transformer=source_to_transformer,
        report_progress=report_progress,
    )

    report_progress("preparing payload")
    payload: ProcessingResponsePayload = {
        # scenario
        "base_input_network": base_input_network,
        "cluster_cost_functions": cluster_cost_functions,
        "source_to_transformer": source_to_transformer,

        # retrofit
        "retrofit_costs": retrofit_costs,
        "input_houses": input_houses,
        "retrofit_measures_usual": retrofit_measures_usual,
        "retrofit_measures_advanced": retrofit_measures_advanced,

        # frontend specific
        "merged_buildings": merged_buildings,
        "clean_network_input": clean_network_input,
        "clean_street_network": clean_street_network,
        "precomputed_solutions": precomputed_solutions,
    }

    return payload


# Debug the process here, by loading the base data from the DB, once the pipeline ran once from the backend.
# Do not under any circumstances push data from here into the DB, that's the backend pipelines job!
# run its main, it will call the function here via an endpoint, this here is just for local development and testing
if __name__ == "__main__":
    import time

    DEBUG_FLAG = True
    curr_quarter = "Stadelhofen_Custom"

    start = time.time()

    # Request base data from DB
    run_info = get_run(curr_quarter)
    if run_info is None:
        print(f"Quarter {curr_quarter} has no run id, please check that the backend pipeline ran at least once")
        exit(1)
    curr_run_id = run_info["run_id"]

    new_cleaned_plot_data: BackendCleanedPlotDataPayload = {
        "plots": [p for p in extract_plots(curr_run_id).values()],
        "buildings": [b for b in extract_buildings(curr_run_id).values()],
    }
    new_street_network_data: BackendSimpleStreetPayload = {
        "nodes": [sn for sn in extract_street_nodes(curr_run_id).values()],
        "edges": [se for se in extract_street_edges(curr_run_id).values()],
        "map": extract_building_map(curr_run_id),
    }
    new_grid_network_data: BackendGridNetworkPayload = {
        "nodes": [gn for gn in extract_grid_nodes(curr_run_id).values()],
        "edges": [ge for ge in extract_grid_edges(curr_run_id).values()],
        "cables": [c for c in extract_cable_types(curr_run_id).values()]
    }
    new_tabula_data: BackendTabulaPayload = {
        "buildings": [t for t in extract_tabula_data(curr_run_id).values()],
    }

    process_backend_data(
        new_cleaned_plot_data,
        new_street_network_data,
        new_grid_network_data,
        new_tabula_data,
        lambda a: None  # dummy callable
    )

    end = time.time()
    print(f"Execution time: {end - start:.3f} seconds")
