import os

from fastapi import FastAPI

from app.api.inbound.core_router import build_router
from app.lifecycle.manager import app_lifecycle

ROOT_PATH = os.getenv("ROOT_PATH", "")

# Global setup for the fastAPI endpoint
api_app = FastAPI(
    title="SGC Python Optimization",
    description="SGC Python Optimization API",
    version="1.0.0",
    lifespan=app_lifecycle,
    root_path=ROOT_PATH,
)

# setup routes
api_app.include_router(build_router())
