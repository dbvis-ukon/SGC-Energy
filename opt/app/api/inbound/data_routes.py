from fastapi import APIRouter, status, Query
from fastapi.responses import JSONResponse

from app.api.outbound.database.db_queries import get_run, extract_plots, extract_buildings
from app.data_models.back_end_model_data import BackendCleanedPlotDataPayload

data_router = APIRouter(prefix="/data", tags=["data"])


@data_router.get("/cleaned_plot_data")
def handle_get_cleaned_data(quarter_id: str = Query(..., description="Quarter id as listed by /model/quarters")):
    curr_quarter = quarter_id

    # retrieve from DB, plots/buildings don't need the quarter's opt data loaded:
    run_info = get_run(curr_quarter)
    if run_info is None:
        print(f"Quarter {curr_quarter} has no run id, please check that the backend pipeline ran at least once")
        return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            content={"message": "Quarter has no run id"})
    curr_run_id = run_info["run_id"]

    payload: BackendCleanedPlotDataPayload = {
        "plots": [p for p in extract_plots(curr_run_id).values()],
        "buildings": [b for b in extract_buildings(curr_run_id).values()],
    }

    return JSONResponse(content=payload)
