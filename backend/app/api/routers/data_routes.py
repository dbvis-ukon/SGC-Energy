from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.data_models.transport_types import CleanedDataPayload
from app.processing.store.data_store import get_data_store

data_router = APIRouter(prefix="/data", tags=["data"])


@data_router.get("/parsed_area_usage")
def get_area_usage():
    data_store = get_data_store()

    return JSONResponse(content={
        "area_usage": data_store.get_area_use_for_transport()
    })


@data_router.get("/parsed_plots")
def get_plots():
    data_store = get_data_store()

    return JSONResponse(content={
        "plots": data_store.get_plots_for_transport(),
    })


@data_router.get("/parsed_buildings")
def get_buildings():
    data_store = get_data_store()

    return JSONResponse(content={
        "buildings": data_store.get_buildings_for_transport(),
    })


@data_router.get("/parsed_building_models")
def get_building_models():
    data_store = get_data_store()

    return JSONResponse(content={
        "building_3d_models": data_store.get_building_models_for_transport()
    })


@data_router.get("/parsed_grid")
def get_grid():
    data_store = get_data_store()

    return JSONResponse(content={
        "nodes": data_store.get_grid_nodes_for_transport(),
        "edges": data_store.grid_edges,
        "cables": data_store.grid_cable_types,
    })


@data_router.get("/cleaned_plot_data")
def get_cleaned_data():
    data_store = get_data_store()

    clean_transport_plots, clean_transport_buildings = data_store.get_cleaned_data_for_transport()

    payload: CleanedDataPayload = {
        "plots": clean_transport_plots,
        "buildings": clean_transport_buildings
    }

    return JSONResponse(content=payload)
