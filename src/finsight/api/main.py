"""FastAPI entrypoint for the retrieval workbench."""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from finsight.api.routes import router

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
