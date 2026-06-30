import traceback
from typing import cast, Any

import httpx

from app.api.clients.backend_client import _make_request, _build_base_url
from app.data_models.back_end_model_data import BackendCleanedPlotDataPayload, BackendGridNetworkPayload


async def get_backend_clean_data() -> BackendCleanedPlotDataPayload:
    """
    Call the backend to get the clean data
    """
    try:
        response = await _make_request("/data/cleaned_plot_data")
    except httpx.ConnectError as e:
        traceback.print_exc() # print the normal traceback first
        # no need to reraise we add a RunTimeError so fastapi can properly close (exit would hard-terminate)
        # but this message is the last thing that's printed
        base_url = _build_base_url()
        raise RuntimeError(
            f"❌ Cannot connect to backend at {base_url}, error: \"httpx.ConnectError: {e}\"\n\n\n"
            f"Hint: Is the backend container up and running correctly under {base_url}?"
        ) from e

    data = response.json()

    parsed: dict[str, Any] = {k: v for k,v in data.items()}

    return cast(BackendCleanedPlotDataPayload, cast(object, parsed))

async def get_backend_grid_data() -> BackendGridNetworkPayload:
    """
    Call the backend to get the clean data
    """
    try:
        response = await _make_request("/data/parsed_grid")
    except httpx.ConnectError as e:
        traceback.print_exc() # print the normal traceback first
        # no need to reraise we add a RunTimeError so fastapi can properly close (exit would hard-terminate)
        # but this message is the last thing that's printed
        base_url = _build_base_url()
        raise RuntimeError(
            f"❌ Cannot connect to backend at {base_url}, error: \"httpx.ConnectError: {e}\"\n\n\n"
            f"Hint: Is the backend container up and running correctly under {base_url}?"
        ) from e

    data = response.json()

    parsed: dict[str, Any] = {k: v for k,v in data.items()}

    return cast(BackendGridNetworkPayload, cast(object, parsed))
