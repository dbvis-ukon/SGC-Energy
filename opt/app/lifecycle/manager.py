from contextlib import asynccontextmanager

import anyio
from fastapi import FastAPI

from app.data_provider.data_store import preload_default_quarter


@asynccontextmanager
async def app_lifecycle(_: FastAPI):
    print("[app_lifecycle] Startup in progress...")

    # blocks startup until the default quarter is ready, the others load on their first request
    await anyio.to_thread.run_sync(preload_default_quarter)

    print("[app_lifecycle] Startup completed!")

    yield

    print("[app_lifecycle] Shutdown in progress...")
