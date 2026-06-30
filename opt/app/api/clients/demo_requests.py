import traceback

import httpx

from .backend_client import _make_request, _build_base_url


async def test_backend_connection() -> bool:
    test_endpoint = "/random-number"

    try:
        response = await _make_request(test_endpoint)
        print(f"[lifecycle] ✅ Backend responded with: {response.json()}")
        return response.status_code == 200
    except httpx.RequestError as e:
        print(f"[lifecycle] ❌ Request to backend failed: {e}")
        return False
    except httpx.HTTPStatusError as e:
        print(f"[lifecycle] ❌ Backend returned error status: {e.response.status_code}")
        return False
    except httpx.ConnectError as e:
        traceback.print_exc() # print the normal traceback first
        # no need to reraise we add a RunTimeError so fastapi can properly close (exit would hard-terminate)
        # but this message is the last thing that's printed
        base_url = _build_base_url()
        raise RuntimeError(
            f"[lifecycle] ❌ Cannot connect to backend at {base_url}, error: \"httpx.ConnectError: {e}\"\n\n\n"
            f"Hint: Is the backend container up and running correctly under {base_url}?"
        ) from e


# used for tunneling test from frontend
async def get_backend_random_number() -> int:
    """
    Call the backend /random-number endpoint and return the int.
    """
    resp = await _make_request("/random-number")
    data = resp.json()
    if "randomNumber" not in data:
        raise ValueError(f"Unexpected backend response: {data}")
    return int(data["randomNumber"])