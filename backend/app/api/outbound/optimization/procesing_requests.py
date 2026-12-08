from typing import TypedDict

from app.api.outbound.optimization.client import run_remote_job
from app.data_models.transport_types import CleanedPlotDataPayload, SimpleStreetPayload, GridNetworkPayload, \
    TabulaPayload


class ProcessDataRequestPayload(TypedDict):
    cleaned_plot_data: CleanedPlotDataPayload
    street_network_data: SimpleStreetPayload
    grid_network_data: GridNetworkPayload
    tabula_data: TabulaPayload


async def get_processed_optimization_data(
        payload: ProcessDataRequestPayload,
):
    """
    Call optimization to create its internal data to be stored in database
    """

    response_data = await run_remote_job("/process_data", payload)
    return response_data
