import asyncio
import contextvars
import time
import traceback
import uuid
from typing import Literal, Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.data_models.back_end_model_data import BackendGridNetworkPayload, BackendCleanedPlotDataPayload, \
    BackendSimpleStreetPayload, BackendTabulaPayload
from app.caching.cache_helper import dev_invalidate_cache_from_meta_file
from app.data_provider.precompute_data import process_backend_data
from app.opt_solver.retrofit_math_model.retrofit_main import CACHE_NAME as RETROFIT_COSTS_CACHE
from app.postprocessing.default_scenario_solution import CACHE_NAME as PRECOMPUTED_SCENARIOS_CACHE
from app.processing.retrofit.prepare_retrofit_data import CACHE_NAME as INPUT_HOUSES_CACHE

# These caches only hash raw files, but their real input is the request payload (= one quarter),
# so they would stay "valid" across quarters. Backend runs therefore always recompute them.
BACKEND_RUN_INVALIDATED_CACHES = [INPUT_HOUSES_CACHE, RETROFIT_COSTS_CACHE, PRECOMPUTED_SCENARIOS_CACHE]

processing_router = APIRouter(tags=["processing"])


class ProcessDataRequest(BaseModel):
    cleaned_plot_data: BackendCleanedPlotDataPayload
    street_network_data: BackendSimpleStreetPayload
    grid_network_data: BackendGridNetworkPayload
    tabula_data: BackendTabulaPayload


JobStatus = Literal["running", "done", "failed"]

# In-memory job store: fine for a local, one-off preprocessing service.
# Jobs are lost on restart (the client then gets a 404 and stops).
_jobs: dict[str, dict[str, Any]] = {}
_current_job: contextvars.ContextVar[str | None] = contextvars.ContextVar("current_job", default=None)


def report_progress(message: str) -> None:
    """Call from anywhere inside the processing code to update the job's
    progress text. No-op when not running inside a job (e.g. in tests)."""
    print("report progress: ", message)
    job_id = _current_job.get()
    if job_id is not None and job_id in _jobs:
        _jobs[job_id]["progress"] = message


class JobCreated(BaseModel):
    job_id: str
    status: JobStatus


class JobState(BaseModel):
    job_id: str
    status: JobStatus
    progress: str | None = None
    elapsed_s: float
    result: Any = None  # set when status == "done"
    error: str | None = None  # traceback when status == "failed"


def _run_job(job_id: str, request_payload: ProcessDataRequest) -> None:
    """Runs in a worker thread, so the event loop stays free to answer polls."""
    _current_job.set(job_id)
    job = _jobs[job_id]
    try:
        # clean run for every backend request, the __main__ debug run in precompute_data keeps its caches
        for cache_name in BACKEND_RUN_INVALIDATED_CACHES:
            dev_invalidate_cache_from_meta_file(cache_name)

        job["result"] = process_backend_data(
            request_payload.cleaned_plot_data,
            request_payload.street_network_data,
            request_payload.grid_network_data,
            request_payload.tabula_data,
            report_progress
        )
        job["status"] = "done"
    except Exception:
        job["error"] = traceback.format_exc()
        job["status"] = "failed"
    finally:
        job["finished_at"] = time.monotonic()


@processing_router.post("/process_data/jobs", status_code=202, response_model=JobCreated)
async def start_process_data(request_payload: ProcessDataRequest) -> JobCreated:
    job_id = uuid.uuid4().hex
    _jobs[job_id] = {
        "status": "running", "progress": "queued", "result": None, "error": None,
        "started_at": time.monotonic(), "finished_at": None,
    }
    # Keep a reference so the task is not garbage-collected mid-run.
    _jobs[job_id]["task"] = asyncio.create_task(asyncio.to_thread(_run_job, job_id, request_payload))
    return JobCreated(job_id=job_id, status="running")


@processing_router.get("/process_data/jobs/{job_id}", response_model=JobState)
async def get_process_data_job(job_id: str) -> JobState:
    job = _jobs.get(job_id)
    if job is None:
        raise HTTPException(404, f"unknown job {job_id} (service restarted?)")
    end = job["finished_at"] or time.monotonic()
    state = JobState(
        job_id=job_id,
        status=job["status"],
        progress=job["progress"],
        elapsed_s=round(end - job["started_at"], 1),
        result=job["result"],
        error=job["error"],
    )
    if job["status"] != "running":
        _jobs.pop(job_id, None)  # delivered once; frees the (large) result
    return state
