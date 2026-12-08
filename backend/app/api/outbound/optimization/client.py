import asyncio
import json
import logging
import os
import time
from functools import lru_cache
from typing import Any

import httpx
from httpx import Response

logger = logging.getLogger(__name__)

OPTIMIZATION_API_URL_INTERNAL = "localhost:6000"
OPTIMIZATION_API_URL_FALLBACK = "sgc-energy-optimization:6000"


def _running_in_container() -> bool:
    # Heuristic: works for Docker/containerd
    if os.path.exists("/.dockerenv"):
        return True
    try:
        with open("/proc/1/cgroup", "rt") as f:
            s = f.read()
        if "docker" in s or "containerd" in s:
            return True
    except Exception:
        pass
    return False


def _format_full_url(url: str) -> str:
    return f"http://{url}"


@lru_cache(maxsize=1)
def _build_base_url() -> str:
    # internal (container-to-container) URL; no proxy prefix here
    from_env = os.getenv("OPTIMIZATION_API_URL")  # no fallback here! we handle it after the running in container check
    if from_env:
        # print("taken from environment variable")
        return _format_full_url(from_env)

    # if we run outside the container
    if not _running_in_container():
        # print("taken from internal variable")
        return _format_full_url(OPTIMIZATION_API_URL_INTERNAL)

    # Fallback
    # print("taken from fallback variable")
    return _format_full_url(OPTIMIZATION_API_URL_FALLBACK)


TIMEOUT = httpx.Timeout(connect=3.0, read=120.0, write=30.0, pool=5.0)
LIMITS = httpx.Limits(max_keepalive_connections=10, max_connections=50)


@lru_cache(maxsize=1)
def get_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=_build_base_url(),
        timeout=TIMEOUT,
        limits=LIMITS,
    )


async def close_client():
    if get_client.cache_info().currsize == 0:
        return  # never created, nothing to close
    await get_client().aclose()
    get_client.cache_clear()


async def _fetch_buffered_response(path: str, client: httpx.AsyncClient,
                                   raise_for_status: bool = True, ) -> httpx.Response:
    """
    GET "path", read the whole body into memory, optionally raise a non-2xx,
    close the underlying connection, then return the Response object.

    Safe to call response.json()/text/content afterward; bytes are buffered.
    """
    resp: Response = await client.get(path)
    try:
        # Read to EOF so the connection can be reused, then optionally raise.
        await resp.aread()
        if raise_for_status:
            resp.raise_for_status()
    finally:
        # Close/release the connection regardless of success/failure.
        await resp.aclose()
    return resp


async def _make_request(path: str) -> httpx.Response:
    """
    Returns a Response whose content is already buffered in memory.
    The underlying connection is closed/released before returning.
    """
    client = get_client()
    return await _fetch_buffered_response(path, client)


async def _make_parallel_requests(paths: dict[str, str]) -> dict[str, httpx.Response]:
    client = get_client()
    keys = list(paths.keys())
    tasks = [_fetch_buffered_response(paths[k], client=client) for k in keys]
    results = await asyncio.gather(*tasks)
    return dict(zip(keys, results))


def _format_validation_error(resp: httpx.Response, payload: Any = None) -> str:
    """Turn a FastAPI 422 body into one readable line per problem."""
    try:
        detail = resp.json().get("detail", resp.text)
    except ValueError:
        return f"{resp.status_code} (non-JSON body): {resp.text[:2000]}"

    if not isinstance(detail, list):  # e.g. HTTPException(422, "some text")
        return f"{resp.status_code}: {detail}"

    lines = [f"{resp.status_code} {resp.request.method} {resp.request.url}: {len(detail)} problem(s)"]
    for err in detail:
        loc = ".".join(str(p) for p in err.get("loc", []))  # e.g. body.plots.3.meta.use
        got = json.dumps(err.get("input"), default=str)[:200]
        lines.append(f"  {loc}: {err.get('msg')} [{err.get('type')}] got={got}")
    if payload is not None and isinstance(payload, dict):
        lines.append(f"  sent top-level keys: {sorted(payload)}")
    return "\n".join(lines)


async def _send_buffered_request(
        method: str,
        path: str,
        client: httpx.AsyncClient,
        *,
        json: Any = None,
        timeout: httpx.Timeout | None = None,
        raise_for_status: bool = True,
) -> httpx.Response:
    """
    Send `method` to `path` with an optional JSON body, read the whole response
    into memory, optionally raise on non-2xx, release the connection, return it.

    Safe to call response.json()/text/content afterward; bytes are buffered.
    """
    resp: Response = await client.request(
        method,
        path,
        json=json,
        # Only override the client's default timeout when one is given
        timeout=timeout if timeout is not None else httpx.USE_CLIENT_DEFAULT,
    )
    try:
        await resp.aread()
        if raise_for_status:
            resp.raise_for_status()
    except httpx.HTTPStatusError as e:
        print(_format_validation_error(e.response, json))
        raise
    finally:
        await resp.aclose()
    return resp


class RemoteJobError(RuntimeError):
    pass


async def run_remote_job(
        path: str,
        payload: Any,
        poll_every: float = 2.0,  # below uvicorn's 5s keep-alive timeout
        heartbeat_every: float = 10.0,
        deadline: float = 60 * 60,
) -> Any:
    """
    POST payload to f"{path}/jobs", then poll f"{path}/jobs/{job_id}" until the
    job is done and return its result. Every request is short, so the normal
    client timeouts apply. Logs each new progress message, plus a heartbeat
    while nothing changes.

    Raises RemoteJobError if the job fails or the service lost it,
    TimeoutError after `deadline` seconds.
    """
    client = get_client()
    started = await _send_buffered_request("POST", f"{path}/jobs", client, json=payload)
    job_id = started.json()["job_id"]
    logger.info("[%s] job %s started", path, job_id)

    last_progress: str | None = None
    last_log = time.monotonic()

    async with asyncio.timeout(deadline):
        while True:
            await asyncio.sleep(poll_every)
            try:
                resp = await _send_buffered_request(
                    "GET", f"{path}/jobs/{job_id}", client, raise_for_status=False
                )
            except (httpx.RemoteProtocolError, httpx.ReadError) as e:
                # polls are idempotent, so a dropped connection is safe to retry
                logger.warning("[%s] poll dropped (%s), retrying", path, type(e).__name__)
                continue
            if resp.status_code == 404:  # Not Found
                raise RemoteJobError(f"[{path}] job {job_id} unknown to the service (restarted?)")
            resp.raise_for_status()
            state = resp.json()

            if state["progress"] != last_progress or time.monotonic() - last_log >= heartbeat_every:
                logger.info("[%s] %6.0fs  %s", path, state["elapsed_s"], state["progress"])
                last_progress, last_log = state["progress"], time.monotonic()

            if state["status"] == "done":
                logger.info("[%s] job %s done after %.0fs", path, job_id, state["elapsed_s"])
                return state["result"]
            if state["status"] == "failed":
                raise RemoteJobError(
                    f"[{path}] job {job_id} failed after {state['elapsed_s']:.0f}s:\n{state['error']}"
                )
