import traceback

import httpx

from app.local_logging import PRINT_RESET, PRINT_SUCC, PRINT_ERR, PRINT_INFO, PRINT_BOLD
from .client import _make_request, _build_base_url


async def test_optimization_connection() -> bool:
    test_endpoint = "/random-number"

    try:
        response = await _make_request(test_endpoint)
        print(f"{PRINT_SUCC}[Opt-Connection] ✅ Optimization responded with: {response.json()}{PRINT_RESET}")
        return response.status_code == 200
    except httpx.RequestError as e:
        print(f"{PRINT_ERR}[Opt-Connection] ❌ Request to optimization failed: {e}{PRINT_RESET}")
        return False
    except httpx.HTTPStatusError as e:
        print(
            f"{PRINT_ERR}[Opt-Connection] ❌ Optimization returned error status: {e.response.status_code}{PRINT_RESET}")
        return False
    except httpx.ConnectError as e:
        traceback.print_exc()  # print the normal traceback first
        # no need to reraise we add a RunTimeError so fastapi can properly close (exit would hard-terminate)
        # but this message is the last thing that's printed
        base_url = _build_base_url()
        raise RuntimeError(
            f"{PRINT_ERR}[Opt-Connection] ❌ Cannot connect to optimization at {base_url}, error: \"httpx.ConnectError: {e}\"\n\n\n{PRINT_RESET}"
            f"{PRINT_INFO}{PRINT_BOLD}Hint: Is the optimization container up and running correctly under {base_url}?"
        ) from e
