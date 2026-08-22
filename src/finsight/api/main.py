"""FastAPI app entrypoint. Builds the LLM, vector store, and compiled graph once at startup."""

from fastapi import FastAPI

from finsight.api.routes import router

app = FastAPI(title="FinSight AI")
app.include_router(router)
