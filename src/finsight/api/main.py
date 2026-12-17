"""FastAPI entrypoint for the retrieval workbench."""

import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from finsight.api.routes import router
from finsight.runtime.errors import RunStorageError

app = FastAPI(title="FinSight Retrieval Lab", version="2.0.0")
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in origins],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["*"],
)
app.include_router(router)


@app.exception_handler(RunStorageError)
async def run_storage_unavailable(_request: Request, _exc: RunStorageError) -> JSONResponse:
    # Durable storage is configured but unreachable: fail closed without exposing the DSN.
    return JSONResponse(status_code=503, content={"detail": "Agent run storage is unavailable."})
