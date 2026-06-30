from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.api.clients import test_backend_connection
from app.api.clients.backend_client import get_client, close_client
from app.data_provider.data_store import get_data_store

@asynccontextmanager
async def app_lifecycle(_: FastAPI):
    print("[app_lifecycle] Startup in progress...")

    _ = get_client()
    print("[app_lifecycle] test connection to back end...")
    await test_backend_connection()
    store = get_data_store()
    await store.load_all_async()  # blocks startup until data is ready

    # print(f"[app_lifecycle] {len(store.base_input_network.vertices)}, {len(store.base_input_network.edges)}")
    print("[app_lifecycle] Startup completed!")

    try:
        yield
    finally:
        # explicitly shut down as part of closing routine
        await close_client()

    print("[app_lifecycle] Shutdown in progress...")
