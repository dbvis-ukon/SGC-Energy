from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.data_provider.data_store import get_data_store

model_router = APIRouter(prefix="/model", tags=["model"])

@model_router.get("/base_network")
def get_base_network():
    curr_data = get_data_store().base_input_network
    formatted_data = curr_data.model_dump_json()
    return JSONResponse(content=formatted_data)
    # Just for testing, the data in there might be under protection!

@model_router.get("/cluster_map")
def get_cluster_map():
    curr_data = get_data_store().cluster_to_input_grid_parts
    return JSONResponse(content=curr_data)

# model_router.post("/solve_network")
# def solve_network(params: Any):
#     store = get_data_store()
#     store.load_all()
#
#     solved_network = sove_current_network(store.base_input_network, params)
#     return JSONResponse(content=solved_network)
