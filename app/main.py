import logging
import mimetypes
import os
import shutil
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.schemas import Attempt, Enrollment, Evidence, Health, ModelInfo, Result
from app.services.benchmark import Benchmark
from app.services.private_artifacts import prepare_root

ROOT = Path(__file__).resolve().parents[1]
logger = logging.getLogger(__name__)


def create_app(root=ROOT):
    @asynccontextmanager
    async def lifespan(app):
        benchmark_root = root
        try:
            benchmark_root = prepare_root(root)
            app.state.benchmark = Benchmark(benchmark_root)
        except (OSError, ValueError, KeyError, RuntimeError, TypeError):
            logger.exception("Benchmark initialization failed")
            app.state.benchmark = None
        finally:
            if benchmark_root != root:
                shutil.rmtree(benchmark_root, ignore_errors=True)
        yield

    api = FastAPI(title="Cadensig", lifespan=lifespan, docs_url=None, redoc_url=None)
    allowed_hosts = ["localhost", "127.0.0.1", "[::1]"]
    allowed_hosts.extend(
        host.strip() for host in os.getenv("CADENSIG_ALLOWED_HOSTS", "").split(",")
        if host.strip()
    )
    allowed_hosts.extend(
        host for key in ("VERCEL_URL", "VERCEL_PROJECT_PRODUCTION_URL")
        if (host := os.getenv(key))
    )
    api.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)

    @api.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError):
        return JSONResponse({"detail": "Invalid benchmark request."}, status_code=422)

    def service():
        if api.state.benchmark is None:
            raise HTTPException(
                503,
                "Frozen artifacts unavailable. Check the local setup guide and restart.",
            )
        return api.state.benchmark

    @api.get("/api/health")
    def health() -> Health:
        return Health(ready=api.state.benchmark is not None)

    @api.get("/api/model")
    def metadata() -> ModelInfo:
        return service().info

    @api.get("/api/benchmark/identities")
    def identities() -> Enrollment:
        return Enrollment(identities=service().identities, samples_per_identity=200)

    @api.get("/api/benchmark/summary")
    def evidence() -> Evidence:
        evidence = service().evidence
        if evidence is None:
            raise HTTPException(503, "Archived benchmark evidence unavailable.")
        return evidence

    @api.post("/api/benchmark/verify")
    def verify(attempt: Attempt) -> Result:
        benchmark = service()
        try:
            return benchmark.verify(attempt)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    # Windows MIME registries can map .mjs to text/plain, which blocks ES modules.
    mimetypes.add_type("application/javascript", ".mjs")
    api.mount("/", StaticFiles(directory=ROOT / "app/static", html=True), name="ui")
    return api


app = create_app()
