from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

from app.api.inbound.data_routes import data_router
from app.api.inbound.demo_routes import demo_router
from app.api.inbound.k8s_routes import k8s_router
from app.api.inbound.processing_routes import processing_router
from app.api.inbound.retrofit_routes import retrofit_router
from app.api.inbound.scenario_routes import scenario_router


# use function to avoid import time side effects
def build_router() -> APIRouter:
    # create global router used by api_app in asgi.py
    combined_router = APIRouter()

    # mount imported inbound
    combined_router.include_router(demo_router)
    combined_router.include_router(k8s_router)
    combined_router.include_router(data_router)
    combined_router.include_router(processing_router)
    combined_router.include_router(retrofit_router)
    combined_router.include_router(scenario_router)

    # add core defaults
    @combined_router.get("/", include_in_schema=False)
    def root(request: Request):
        # "swagger_ui_html" is the FastAPI-internal route name for /docs
        url = request.url_for("swagger_ui_html")
        return RedirectResponse(url=url)  # careful the redirect uses the root_path set in asgi.py!

    return combined_router
