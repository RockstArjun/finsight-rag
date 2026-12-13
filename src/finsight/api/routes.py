"""Retrieval workbench API routes."""

from fastapi import APIRouter, HTTPException

from finsight.api import services
from finsight.api.schemas import (
    EvaluationReport,
    EvaluationStatus,
    HealthResponse,
    SearchRequest,
    SearchResponse,
)

router = APIRouter(prefix="/api/v1")


@router.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse.model_validate(services.health())


@router.post("/retrieval/search", response_model=SearchResponse)
def retrieval_search(request: SearchRequest):
    try:
        return SearchResponse.model_validate(
            services.search(
                request.query,
                request.mode,
                request.top_k,
                request.candidate_k,
                request.filters,
                request.expand_context,
            )
        )
    except Exception as exc:
        raise HTTPException(
            status_code=503, detail={"code": "retrieval_unavailable", "message": str(exc)}
        ) from exc


@router.get("/evaluation/status", response_model=EvaluationStatus)
def evaluation_status():
    return EvaluationStatus.model_validate(services.evaluation_status())


@router.get("/evaluation/report", response_model=EvaluationReport)
def evaluation_report():
    return EvaluationReport.model_validate(services.evaluation_report())
