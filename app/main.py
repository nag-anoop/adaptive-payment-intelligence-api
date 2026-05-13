from contextlib import asynccontextmanager
from time import perf_counter

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.core.logging import configure_logging, get_logger
from app.core.errors import ApiError, ValidationError
from app.db.session import init_db
from app.api.v1.health import router as health_router
from app.api.v1.tenants import router as tenant_router
from app.api.v1.mandates import router as mandates_router
from app.api.v1.recommendations import router as recommendations_router
from app.api.v1.handoffs import router as handoffs_router
from app.api.v1.audit import router as audit_router
from app.api.v1.intelligence import router as intelligence_router
from app.api.v1.metrics import router as metrics_router
from app.api.v1.balances import router as balances_router
from app.api.v1.docs_chat import router as docs_chat_router
from app.api.v1.obligations import router as obligations_router
from app.api.v1.analytics import router as analytics_router
from app.api.internal_metrics import router as internal_metrics_router
from app.services.metrics_service import MetricsService

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app_instance: FastAPI):
    init_db()
    logger.info("Database schema initialized")
    yield


app = FastAPI(
    title="Adaptive Payment Intelligence API",
    version="0.1.0",
    openapi_url="/api/v1/openapi.json",
    docs_url="/api/v1/docs",
    redoc_url="/api/v1/redoc",
    lifespan=lifespan,
)
app.state.max_request_bytes = settings.max_request_bytes
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_allow_origins.split(",") if origin.strip()],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["X-API-Key", "X-Partner-Id", "X-Trace-Id", "X-Idempotency-Key", "Content-Type"],
)

app.include_router(health_router, prefix="/api/v1")
app.include_router(tenant_router, prefix="/api/v1")
app.include_router(mandates_router, prefix="/api/v1")
app.include_router(recommendations_router, prefix="/api/v1")
app.include_router(handoffs_router, prefix="/api/v1")
app.include_router(audit_router, prefix="/api/v1")
app.include_router(intelligence_router, prefix="/api/v1")
app.include_router(metrics_router, prefix="/api/v1")
app.include_router(balances_router, prefix="/api/v1")
app.include_router(docs_chat_router, prefix="/api/v1")
app.include_router(obligations_router, prefix="/api/v1")
app.include_router(analytics_router, prefix="/api/v1")
app.include_router(internal_metrics_router)

@app.middleware("http")
async def add_trace_id(request: Request, call_next):
    started_at = perf_counter()
    trace_id = request.headers.get("X-Trace-Id") or request.headers.get("x-trace-id")
    if not trace_id:
        import uuid

        trace_id = str(uuid.uuid4())
    request.state.trace_id = trace_id
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > settings.max_request_bytes:
        return JSONResponse(
            status_code=422,
            content={"error": "Request body is too large", "code": "VALIDATION_ERROR", "trace_id": trace_id},
        )
    MetricsService.increment("requests_total", {"method": request.method, "path": request.url.path})
    response = await call_next(request)
    duration = perf_counter() - started_at
    response.headers["X-Trace-Id"] = trace_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    MetricsService.observe(
        "request_duration_seconds",
        duration,
        {"method": request.method, "path": request.url.path, "status": str(response.status_code)},
    )
    if response.status_code >= 400:
        MetricsService.increment("errors_total", {"status": str(response.status_code), "path": request.url.path})
    return response


@app.exception_handler(ApiError)
async def api_error_handler(request: Request, exc: ApiError):
    logger.warning("API error", extra={"trace_id": request.state.trace_id, "error_code": exc.code})
    if exc.code == "AUTHENTICATION_ERROR":
        MetricsService.increment("auth_failures_total", {"path": request.url.path})
    if exc.code == "RATE_LIMIT_EXCEEDED":
        MetricsService.increment("rate_limits_total", {"path": request.url.path})
    if exc.code == "IDEMPOTENCY_CONFLICT":
        MetricsService.increment("idempotency_conflicts_total", {"path": request.url.path})
    if exc.code in {"COMPLIANCE_VIOLATION", "POLICY_VIOLATION"}:
        MetricsService.increment("blocked_actions_total", {"path": request.url.path})
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.message,
            "code": exc.code,
            "trace_id": request.state.trace_id,
        },
    )


@app.exception_handler(ValidationError)
async def validation_error_handler(request: Request, exc: ValidationError):
    logger.warning("Validation error", extra={"trace_id": request.state.trace_id, "error_code": exc.code})
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.message,
            "details": exc.details,
            "code": exc.code,
            "trace_id": request.state.trace_id,
        },
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled exception", exc_info=exc, extra={"trace_id": request.state.trace_id})
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "code": "INTERNAL_SERVER_ERROR",
            "trace_id": request.state.trace_id,
        },
    )
