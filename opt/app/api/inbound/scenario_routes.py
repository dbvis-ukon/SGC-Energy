from typing import Optional, TypedDict

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.data_models.back_end_model_data import BuildingMetaData, Base3DGeometryType, \
    CleanPlotData
from app.data_models.input_grid_model import NetworkParams, InputUserNetwork
from app.api.outbound.database.db_queries import list_quarters
from app.config.feature_flags import SCENARIO_LOCK
from app.data_models.output_models import SolverInfeasibleError
from app.data_models.process_model import PrecomputedScenario
from app.api.inbound.quarter_dependency import quarter_store
from app.data_provider.data_store import DataStore, resolve_default_quarter
from app.constants.network_defaults import DN_CATALOG_BACKBONE, DN_CATALOG_CLUSTER
from app.helper.helper_functions import sanitize_floats
from app.constants.network_defaults import DEFAULT_NETWORK_PARAMS
from app.postprocessing.solve_and_clean import solve_and_clean_network
from app.postprocessing.default_scenario_solution import solve_fixed_scenario


class SimplifiedCleanBuildingData(TypedDict):
    id: int
    meta: BuildingMetaData
    model: Base3DGeometryType


class SimplifiedDataPayload(TypedDict):
    plots: list[CleanPlotData]
    buildings: list[SimplifiedCleanBuildingData]


# scenario set, nothing else          -> stored solution from the backend pipeline (the only option when locked)
# scenario set + param/ifs/save       -> that fixed scenario (PRECOMPUTED_SCENARIOS) solved freshly, user_input ignored
# scenario unset                      -> custom scenario from user_input
class ScenarioSolveRequest(BaseModel):
    scenario: Optional[PrecomputedScenario] = None  # fixed scenario (optimal/hp/dh/mixed), None = custom
    param: Optional[NetworkParams] = None  # Fallback: DEFAULT_NETWORK_PARAMS
    user_input: Optional[InputUserNetwork] = None  # custom only. Fallback: no per-cluster/global constraints
    ifs: bool = False  # If True: two-phase nonlinear solve (solve_current_network_two_phase)
    save_solution: bool = False  # If True: write solution txt files to debug_output/solutions


scenario_router = APIRouter(prefix="/model", tags=["scenario"])


@scenario_router.get("/building_lookup")
def get_building_lookup(data_store: DataStore = Depends(quarter_store)):

    building_lookup = {
        x["id"]: {
            "ids_merged": x["ids_merged"],
            "id_plot": x["id_plot"]
        } for x in data_store.merged_buildings}

    return JSONResponse(content=building_lookup)


@scenario_router.get("/base_state")
def get_base_state(store: DataStore = Depends(quarter_store)):

    valid_result = sanitize_floats(store.clean_network_input.model_dump())

    return {"result": valid_result}


@scenario_router.get("/street_network")
def get_street_network(store: DataStore = Depends(quarter_store)):

    valid_result = sanitize_floats(store.clean_street_network.model_dump())

    return {"result": valid_result}


@scenario_router.get("/params")
def get_params():
    return {"result": DEFAULT_NETWORK_PARAMS.model_dump()}


# DN pipe catalog (backbone + house-connection classes) — lets the frontend offer a dropdown
# for NetworkParams.dn_reference instead of hardcoding DN class names
@scenario_router.get("/dn_catalog")
def get_dn_catalog():
    return {"result": {"backbone": DN_CATALOG_BACKBONE, "cluster": DN_CATALOG_CLUSTER}}


# All quarters stored in the DB with their outlines, for the frontend's quarter overview.
# served = the quarter has stored opt data, so it can be entered (quarter-bound routes take ?quarter_id=).
# Read straight from the DB, so quarters from a backend run show up without restarting opt.
@scenario_router.get("/quarters")
def get_quarters():
    quarters = [
        {"quarter_id": q["quarter_id"], "name": q["name"], "boundary": q["boundary"], "served": q["has_opt_data"]}
        for q in list_quarters()
    ]
    return {"result": {"quarters": quarters, "default_quarter_id": resolve_default_quarter()}}


# Deployment features the frontend adapts its UI to (e.g. hides the custom scenario when locked)
@scenario_router.get("/features")
def get_features():
    return {"result": {"scenario_lock": SCENARIO_LOCK}}


@scenario_router.post("/custom_result")
def get_custom_result(body: ScenarioSolveRequest, store: DataStore = Depends(quarter_store)):

    scenario = body.scenario
    use_stored = scenario is not None and body.param is None and not body.ifs and not body.save_solution
    if SCENARIO_LOCK and not use_stored:
        raise HTTPException(status_code=403, detail="Only the precomputed scenarios are available in this deployment")

    try:
        if use_stored:
            print(f"use stored {scenario} solution")
            solved_network = store.precomputed_solutions.get(scenario)
            if solved_network is None:
                return {"status": f"No stored {scenario} solution, try again later...", "result": None}

        elif scenario is not None:
            # same scenario definition as the stored one (PRECOMPUTED_SCENARIOS), only params/flags differ
            print(f"solve {scenario} freshly")
            solved_network = solve_fixed_scenario(
                scenario,
                net=store.base_input_network,
                cluster_cost_functions=store.cluster_cost_functions,
                retrofit_costs=store.retrofit_costs,
                source_to_transformer=store.source_to_transformer,
                param=body.param or DEFAULT_NETWORK_PARAMS,
                ifs=body.ifs,
                save_solution=body.save_solution,
            )

        else:
            print("solve custom freshly")
            new_solved_network = solve_and_clean_network(
                net=store.base_input_network,
                param=body.param or DEFAULT_NETWORK_PARAMS,
                cluster_cost_functions=store.cluster_cost_functions,
                retrofit_costs=store.retrofit_costs,
                source_to_transformer=store.source_to_transformer,
                ifs=body.ifs,
                user_input=body.user_input,
                save_solution=body.save_solution,
            )
            solved_network = sanitize_floats(new_solved_network.model_dump())

    except SolverInfeasibleError as e:
        return {"status": str(e.termination_condition), "result": None}

    print("return result")
    return {"result": solved_network}
