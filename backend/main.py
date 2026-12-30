"""FastAPI application entrypoint for RKS AI Automation OS."""

from collections import defaultdict, deque
from contextlib import asynccontextmanager
import time

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from sqlalchemy import text

from backend.agents.seeder import seed_core_organization
from backend.api import admin_hr, approvals, auth, commercial, enterprise, governance, orchestration, paperclip, workforce
from backend.core.config import get_settings
from backend.core.database import get_session_factory
from backend.core.logging import configure_logging, get_logger

REQUEST_COUNT = Counter(
    "rks_http_requests_total", "Total HTTP requests", ["method", "path", "status"]
)
REQUEST_LATENCY = Histogram(
    "rks_http_request_duration_seconds", "HTTP request duration in seconds", ["path"]
)

_RATE_LIMIT_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    if settings.app_env == "production":
        if "change-me" in settings.jwt_secret_key or "dev-only" in settings.jwt_secret_key or len(settings.jwt_secret_key) < 32:
            raise RuntimeError("Unsafe JWT_SECRET_KEY in production environment.")
        if "change-me" in settings.csrf_secret_key or "dev-only" in settings.csrf_secret_key or len(settings.csrf_secret_key) < 24:
            raise RuntimeError("Unsafe CSRF_SECRET_KEY in production environment.")
    configure_logging(settings.log_level)
    logger = get_logger("rks.startup")
    factory = get_session_factory()
    async with factory() as db:
        seed_result = await seed_core_organization(db, settings.tenant_id)
    logger.info("rks_control_plane_ready", **seed_result)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="RKS AI Automation OS – Control Plane API",
        version="1.0.0",
        description="RKS Global AI Consulting Pvt. Ltd. — 100-Agent Autonomous Company Operating System",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def rate_limit_and_metrics(request: Request, call_next):
        forwarded_for = request.headers.get("x-forwarded-for", "")
        client_ip = forwarded_for.split(",")[0].strip() if forwarded_for else (request.client.host if request.client else "unknown")
        now = time.time()
        bucket = _RATE_LIMIT_BUCKETS[client_ip]
        while bucket and now - bucket[0] > 60.0:
            bucket.popleft()
        if len(bucket) >= 600 and request.url.path not in {"/health", "/metrics"}:
            return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})
        bucket.append(now)

        started = time.perf_counter()
        response = await call_next(request)
        elapsed = time.perf_counter() - started
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        REQUEST_COUNT.labels(request.method, request.url.path, str(response.status_code)).inc()
        REQUEST_LATENCY.labels(request.url.path).observe(elapsed)
        return response

    @app.get("/health", tags=["Health"])
    async def health():
        return {"status": "ok", "service": settings.app_name, "env": settings.app_env}

    @app.get("/ready", tags=["Health"])
    async def readiness():
        factory = get_session_factory()
        async with factory() as db:
            await db.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected"}

    @app.get("/metrics", tags=["Monitoring"])
    async def metrics():
        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

    app.include_router(auth.router)
    app.include_router(workforce.router)
    app.include_router(orchestration.router)
    app.include_router(approvals.router)
    app.include_router(commercial.router)
    app.include_router(governance.router)
    app.include_router(admin_hr.router)
    app.include_router(enterprise.router)
    app.include_router(paperclip.router)

    return app


app = create_app()
