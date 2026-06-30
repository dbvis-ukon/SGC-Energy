import asyncio
import os
from functools import lru_cache

import httpx
from httpx import Response

BACKEND_API_URL_INTERNAL = "localhost:5001"
BACKEND_API_URL_FALLBACK = "sgc-energy-backend:5001"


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
    from_env = os.getenv("BACKEND_API_URL")  # no fallback here! we handle it after the running in container check
    if from_env:
        # print("taken from environment variable")
        return _format_full_url(from_env)

    # if we run outside the container
    if not _running_in_container():
        # print("taken from internal variable")
        return _format_full_url(BACKEND_API_URL_INTERNAL)

    # Fallback
    # print("taken from fallback variable")
    return _format_full_url(BACKEND_API_URL_FALLBACK)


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
    client = get_client()
    await client.aclose()
    # Avoid reusing a closed instance (useful for tests/hot-reload)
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
