from contextlib import asynccontextmanager

from fastapi import FastAPI


@asynccontextmanager
async def app_lifecycle(_: FastAPI):
    print("[app_lifecycle] Startup in progress...")

    print("[app_lifecycle] Startup completed!")
    yield

    print("[app_lifecycle] Shutdown in progress...")
