from __future__ import annotations

import random
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import delete_run, get_export_path, get_run, initialize_database, list_runs, save_run
from app.models import (
    CompareResponse,
    CoverageMode,
    SelectedNumbersResponse,
    SolveRequest,
    SolveResponse,
    SolverProfile,
    VerificationReport,
    VerifySolutionRequest,
)
from app.paths import resource_root
from app.solver import compare_profiles, solve_request
from app.verifier import verify_solution


BASE_DIR = resource_root()

app = FastAPI(title="Optimal Samples Selection System")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.on_event("startup")
def startup() -> None:
    initialize_database()


@app.get("/")
def index() -> FileResponse:
    return FileResponse(BASE_DIR / "templates" / "index.html")


@app.get("/manifest.webmanifest")
def manifest() -> FileResponse:
    return FileResponse(BASE_DIR / "static" / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/service-worker.js")
def service_worker() -> FileResponse:
    return FileResponse(BASE_DIR / "static" / "service-worker.js", media_type="application/javascript")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/select/random", response_model=SelectedNumbersResponse)
def select_random_numbers(payload: dict) -> SelectedNumbersResponse:
    m = int(payload["m"])
    n = int(payload["n"])
    if n > m:
        raise HTTPException(status_code=400, detail="n must be less than or equal to m")
    numbers = sorted(random.sample(range(1, m + 1), n))
    return SelectedNumbersResponse(numbers=numbers)


@app.post("/api/solve", response_model=SolveResponse)
def solve(payload: SolveRequest) -> SolveResponse:
    result = solve_request(payload)
    run_id, storage_name = save_run(payload, result.groups)
    result.metadata.storage_name = storage_name
    return SolveResponse(
        run_id=run_id,
        parameters=payload,
        groups=result.groups,
        result_count=len(result.groups),
        metadata=result.metadata,
        verification=result.verification,
    )


@app.post("/api/compare", response_model=CompareResponse)
def compare(payload: SolveRequest) -> CompareResponse:
    return CompareResponse(profiles=compare_profiles(payload))


@app.post("/api/verify", response_model=VerificationReport)
def verify(payload: VerifySolutionRequest) -> VerificationReport:
    return verify_solution(payload.parameters, payload.groups)


@app.get("/api/runs")
def api_list_runs() -> list[dict]:
    return [run.model_dump() for run in list_runs()]


@app.get("/api/runs/{run_id}")
def api_get_run(run_id: int) -> dict:
    run = get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return run.model_dump()


@app.get("/api/runs/{run_id}/verify", response_model=VerificationReport)
def api_verify_run(run_id: int) -> VerificationReport:
    run = get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    request = SolveRequest(
        m=run.m,
        n=run.n,
        k=run.k,
        j=run.j,
        s=run.s,
        mode=CoverageMode(run.mode),
        profile=SolverProfile.BALANCED,
        quota=run.quota,
        numbers=run.numbers,
        allow_exact=False,
    )
    return verify_solution(request, run.groups)


@app.delete("/api/runs/{run_id}")
def api_delete_run(run_id: int) -> dict:
    if not delete_run(run_id):
        raise HTTPException(status_code=404, detail="Run not found")
    return {"deleted": True, "run_id": run_id}


@app.get("/api/runs/{run_id}/download")
def api_download_run(run_id: int) -> FileResponse:
    export_path = get_export_path(run_id)
    if export_path is None:
        raise HTTPException(status_code=404, detail="Export file not found")
    return FileResponse(export_path, filename=export_path.name, media_type="application/octet-stream")
