from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.processing.store.data_store import get_data_store


@asynccontextmanager
async def app_lifecycle(_: FastAPI):
    print("[app_lifecycle] Startup in progress...")

    get_data_store().load_all()
    print("[app_lifecycle] Startup completed!")
    yield

    print("[app_lifecycle] Shutdown in progress...")
