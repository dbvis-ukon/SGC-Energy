from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

from app.api.routers.model_routes import model_router
from app.api.routers.demo_routes import demo_router
from app.api.routers.k8s_routes import k8s_router
from app.api.routers.retrofit_router import retrofit_router


# use function to avoid import time side effects
def build_router() -> APIRouter:
    # create global router used by api_app in asgi.py
    combined_router = APIRouter()

    # mount imported routers
    combined_router.include_router(demo_router)
    combined_router.include_router(model_router)
    combined_router.include_router(k8s_router)
    combined_router.include_router(retrofit_router)

    # add core defaults
    @combined_router.get("/", include_in_schema=False)
    def root(request: Request):
        # "swagger_ui_html" is the FastAPI-internal route name for /docs
        url = request.url_for("swagger_ui_html")
        return RedirectResponse(url=url)  # careful the redirect uses the root_path set in asgi.py!

    return combined_router
