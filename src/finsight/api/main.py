"""FastAPI entrypoint for the retrieval workbench."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from finsight.api.auth import bootstrap_enterprise_on_startup
from finsight.api.openapi import (
    API_CONTACT,
    API_DESCRIPTION,
    API_LICENSE,
    API_SERVERS,
    API_SUMMARY,
    API_TITLE,
    API_VERSION,
    OPENAPI_TAGS,
    configure_openapi,
)
from finsight.api.rate_limit import RateLimitExceededError
from finsight.api.routes import router
from finsight.config.secrets import load_startup_secrets
from finsight.enterprise.models import (
    AuthenticationError,
    AuthorizationError,
    EnterpriseStoreError,
    QuotaExceededError,
)
from finsight.observability.context import (
    new_correlation_id,
    reset_correlation_id,
    set_correlation_id,
)
from finsight.observability.models import TelemetryStoreError
from finsight.runtime.errors import RunStorageError

load_startup_secrets()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    bootstrap_enterprise_on_startup()
    yield


app = FastAPI(
    title=API_TITLE,
    summary=API_SUMMARY,
    description=API_DESCRIPTION,
    version=API_VERSION,
    contact=API_CONTACT,
    license_info=API_LICENSE,
    servers=API_SERVERS,
    openapi_tags=OPENAPI_TAGS,
    docs_url=None,
    redoc_url=None,
    lifespan=lifespan,
)
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in origins],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
    expose_headers=[
        "X-Correlation-ID",
        "X-RateLimit-Limit",
        "X-RateLimit-Remaining",
        "Retry-After",
    ],
)
app.include_router(router)
configure_openapi(app)


@app.middleware("http")
async def correlation_id_middleware(request: Request, call_next):
    incoming = (
        request.headers.get("X-Correlation-ID") or request.headers.get("X-Request-ID") or ""
    ).strip()[:128]
    corr_id = incoming or new_correlation_id()
    token = set_correlation_id(corr_id)
    try:
        response = await call_next(request)
    finally:
        reset_correlation_id(token)
    response.headers["X-Correlation-ID"] = corr_id
    rl_headers = getattr(request.state, "rate_limit_headers", None)
    if isinstance(rl_headers, dict):
        for key, value in rl_headers.items():
            response.headers[key] = str(value)
    return response


@app.exception_handler(RunStorageError)
async def run_storage_unavailable(_request: Request, _exc: RunStorageError) -> JSONResponse:
    # Durable storage is configured but unreachable: fail closed without exposing the DSN.
    return JSONResponse(status_code=503, content={"detail": "Agent run storage is unavailable."})


@app.exception_handler(AuthenticationError)
async def authentication_failed(_request: Request, exc: AuthenticationError) -> JSONResponse:
    return JSONResponse(
        status_code=401,
        content={"detail": str(exc)},
        headers={"WWW-Authenticate": "Bearer"},
    )


@app.exception_handler(AuthorizationError)
async def authorization_failed(_request: Request, exc: AuthorizationError) -> JSONResponse:
    return JSONResponse(status_code=403, content={"detail": str(exc)})


@app.exception_handler(QuotaExceededError)
async def quota_exceeded(_request: Request, exc: QuotaExceededError) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={"detail": str(exc), "metric": exc.metric, "limit": exc.limit},
    )


@app.exception_handler(EnterpriseStoreError)
async def enterprise_store_unavailable(
    _request: Request, _exc: EnterpriseStoreError
) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "Enterprise storage is unavailable."})


@app.exception_handler(TelemetryStoreError)
async def telemetry_store_unavailable(
    _request: Request, _exc: TelemetryStoreError
) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "Telemetry storage is unavailable."})


@app.exception_handler(RateLimitExceededError)
async def rate_limit_exceeded(_request: Request, exc: RateLimitExceededError) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={
            "detail": str(exc),
            "limit": exc.limit,
            "retry_after_seconds": exc.retry_after_seconds,
        },
        headers={
            "Retry-After": str(exc.retry_after_seconds),
            "X-RateLimit-Limit": str(exc.limit),
            "X-RateLimit-Remaining": "0",
        },
    )
