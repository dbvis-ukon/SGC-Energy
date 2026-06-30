from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.data_models.retrofit_model import InputHouseData, RetrofitData, RetrofitCostsUserParameters
from app.data_provider.data_store import get_data_store
from app.data_provider.processing.sample.retrofit import get_custom_house_input_data, get_custom_retrofit_data
from app.opt_solver.retrofit_math_model.retrofit_main import calculate_single_retrofit_measure, convert_to_clean_retrofit_cost

class ExistingResultRequest(BaseModel):
    id: int

class CustomHouseInputDataRequest(BaseModel):
    existing_id: int
    new_input: InputHouseData
    new_retrofit: RetrofitData
    cost_params: RetrofitCostsUserParameters | None = None

retrofit_router = APIRouter(prefix="/retrofit", tags=["retrofit"])


import math

def sanitize_floats(obj):
    if isinstance(obj, (int, float)):
        if math.isinf(obj) or math.isnan(obj):
            return None
    elif isinstance(obj, dict):
        return {k: sanitize_floats(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [sanitize_floats(v) for v in obj]
    return obj


@retrofit_router.get("/cost_parameters")
def get_cost_parameters():
    return get_data_store().retrofit_costs_user_parameters


@retrofit_router.get("/available_houses")
def get_available_houses():
    datastore = get_data_store()
    return {
        "houses": datastore.input_houses,
        "measures_usual": datastore.retrofit_measures_usual,
        "measures_advanced": datastore.retrofit_measures_advanced,
    }



@retrofit_router.post("/custom_result")
def get_custom_result(body: CustomHouseInputDataRequest):
    datastore = get_data_store()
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

    valid_result = sanitize_floats(convert_to_clean_retrofit_cost(custom_result).model_dump())

    return {"result": valid_result}

@retrofit_router.post("/existing_result")
def get_existing_result(body: ExistingResultRequest):
    datastore = get_data_store()
    input_houses_lookup = {h.id: h for h in datastore.input_houses}
    retrofit_measures_lookup = {r.id: r for r in datastore.retrofit_measures_advanced}

    if body.id not in input_houses_lookup or body.id not in retrofit_measures_lookup:
        raise HTTPException(status_code=404, detail="Result not found")

    existing_result = calculate_single_retrofit_measure(
        input_houses_lookup[body.id],
        retrofit_measures_lookup[body.id],
        user_params=datastore.retrofit_costs_user_parameters,
    )

    existing_result = sanitize_floats(convert_to_clean_retrofit_cost(existing_result).model_dump())
    #print(existing_result)

    return {"result": existing_result}




