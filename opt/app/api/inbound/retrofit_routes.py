import copy
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from app.data_models.input_grid_model import NetworkParams
from app.data_models.retrofit_model import InputHouseData, RetrofitData, RetrofitCostsUserParameters, MeasureCatalog
from app.api.inbound.quarter_dependency import quarter_store
from app.constants.retrofit_defaults import DEFAULT_USER_PARAMETERS
from app.data_provider.data_store import DataStore
from app.helper.helper_functions import sanitize_floats
from app.constants.network_defaults import DEFAULT_NETWORK_PARAMS
from app.constants.retrofit_defaults import ENVELOPE_MEASURES
from app.opt_solver.retrofit_math_model.retrofit_main import calculate_single_retrofit_measure, \
    convert_to_clean_retrofit_output
from app.processing.retrofit.input_retrofit_helper import convert_to_input_house
from app.processing.retrofit.prepare_retrofit_data import get_tabula_data_for_house


class ExistingResultRequest(BaseModel):
    id: int
    param: NetworkParams | None = None  # Fallback: DEFAULT_NETWORK_PARAMS


class CustomHouseInputDataRequest(BaseModel):
    existing_id: int
    new_input: InputHouseData
    new_retrofit: RetrofitData
    cost_params: RetrofitCostsUserParameters | None = None
    param: NetworkParams | None = None  # Fallback: DEFAULT_NETWORK_PARAMS


class RebuildHouseRequest(BaseModel):
    id: int
    iwu_size: str  # SFH | TH | MFH | AB
    iwu_age: str  # A - L
    attic_heated: Optional[bool] = None  # user override, else TABULA attic_cond
    heritage_protected: Optional[bool] = None  # user override, else building meta


# Retrofit data is per quarter (see the TODO on DataStore): every route on a house takes ?quarter_id=
retrofit_router = APIRouter(prefix="/retrofit", tags=["retrofit"])


@retrofit_router.get("/cost_parameters")
def get_cost_parameters():
    return DEFAULT_USER_PARAMETERS  # the same for every quarter


@retrofit_router.get("/measure_catalog", response_model=MeasureCatalog)
def get_measure_catalog():
    return ENVELOPE_MEASURES


@retrofit_router.get("/available_houses")
def get_available_houses(datastore: DataStore = Depends(quarter_store)):
    return {
        "houses": datastore.input_houses,
        "measures_usual": datastore.retrofit_measures_usual,
        "measures_advanced": datastore.retrofit_measures_advanced,
    }


# Rebuild a house from its LoD2 geometry with another TABULA size/age class.
@retrofit_router.post("/rebuild_house")
def rebuild_house(body: RebuildHouseRequest, datastore: DataStore = Depends(quarter_store)):
    if datastore.tabula_houses is None:
        raise HTTPException(status_code=503, detail="TABULA data not loaded")

    building = next((b for b in datastore.merged_buildings if b["id"] == body.id), None)
    if building is None:
        raise HTTPException(status_code=404, detail="Building not found")

    building = copy.deepcopy(building)
    building["meta"]["iwu_size"] = body.iwu_size
    building["meta"]["iwu_age"] = body.iwu_age
    if body.heritage_protected is not None:
        building["meta"]["heritage_protected"] = body.heritage_protected

    try:
        tabula = get_tabula_data_for_house(datastore.tabula_houses, datastore.tabula_measures_usual,
                                           datastore.tabula_measures_advanced, body.iwu_age, body.iwu_size)
    except (ValueError, AttributeError):
        raise HTTPException(status_code=422, detail="Invalid iwu_size or iwu_age")
    if tabula is None:
        raise HTTPException(status_code=422, detail="No TABULA house for this class")

    house, measures_usual, measures_advanced = convert_to_input_house(building, *tabula, body.attic_heated)
    return {"house": house, "measures_usual": measures_usual, "measures_advanced": measures_advanced}


@retrofit_router.post("/custom_result")
def get_custom_result(body: CustomHouseInputDataRequest, datastore: DataStore = Depends(quarter_store)):
    input_houses_lookup = {h.id: h for h in datastore.input_houses}
    retrofit_measures_lookup = {r.id: r for r in datastore.retrofit_measures_advanced}

    existing_house_id = body.existing_id
    user_params = body.cost_params or datastore.retrofit_costs_user_parameters

    if existing_house_id not in retrofit_measures_lookup:
        raise HTTPException(status_code=404, detail="No valid base entry found")

    try:
        custom_result = calculate_single_retrofit_measure(
            body.new_input,
            body.new_retrofit,
            user_params=user_params,
        )
    except Exception as e:
        print(f"calculation failed with: {e}")
        print(f"retrying with existing values for id: {existing_house_id}")

        try:
            custom_result = calculate_single_retrofit_measure(
                input_houses_lookup[existing_house_id],
                retrofit_measures_lookup[existing_house_id],
                user_params=user_params,
            )
        except Exception as e:
            print(f"calculation with existing values failed with: {e}")
            raise HTTPException(status_code=422, detail="Valid Syntax but invalid values")

    valid_result = sanitize_floats(
        convert_to_clean_retrofit_output(custom_result, body.param or DEFAULT_NETWORK_PARAMS, user_params).model_dump())

    return {"result": valid_result}


@retrofit_router.post("/existing_result")
def get_existing_result(body: ExistingResultRequest, datastore: DataStore = Depends(quarter_store)):
    input_houses_lookup = {h.id: h for h in datastore.input_houses}
    retrofit_measures_lookup = {r.id: r for r in datastore.retrofit_measures_advanced}

    if body.id not in input_houses_lookup or body.id not in retrofit_measures_lookup:
        raise HTTPException(status_code=404, detail="Result not found")

    existing_result = calculate_single_retrofit_measure(
        input_houses_lookup[body.id],
        retrofit_measures_lookup[body.id],
        user_params=datastore.retrofit_costs_user_parameters,
    )

    existing_result = sanitize_floats(
        convert_to_clean_retrofit_output(existing_result, body.param or DEFAULT_NETWORK_PARAMS,
                                         datastore.retrofit_costs_user_parameters).model_dump())
    # print(existing_result)

    return {"result": existing_result}
