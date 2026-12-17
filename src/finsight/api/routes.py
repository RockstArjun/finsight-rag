"""Retrieval workbench API routes."""

import json

from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import StreamingResponse

from finsight.api import services
from finsight.api.schemas import (
    AgentRunRequest,
    AgentRunResponse,
    EvaluationJobStatus,
    EvaluationQuery,
    EvaluationReport,
    EvaluationRunRequest,
    EvaluationStatus,
    GatewayCatalog,
    HealthResponse,
    JudgmentRequest,
    JudgmentResponse,
    ResearchChatRequest,
    SearchRequest,
    SearchResponse,
)

router = APIRouter(prefix="/api/v1")


@router.post("/agents/runs", response_model=AgentRunResponse, status_code=202)
def create_agent_run(request: AgentRunRequest, idempotency_key: str = Header(alias="Idempotency-Key")):
    try:
        return AgentRunResponse.model_validate(
            services.start_agent_run(request.model_dump(exclude_none=True), idempotency_key)
        )
    except (ValueError, PermissionError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/agents/runs/{run_id}", response_model=AgentRunResponse)
def read_agent_run(run_id: str):
    run = services.get_agent_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Agent run was not found.")
    return AgentRunResponse.model_validate(run)


@router.post("/agents/runs/{run_id}/cancel", response_model=AgentRunResponse)
def stop_agent_run(run_id: str):
    run = services.cancel_agent_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Agent run was not found.")
    return AgentRunResponse.model_validate(run)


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


@router.get("/evaluation/queries", response_model=list[EvaluationQuery])
def evaluation_queries():
    return services.evaluation_queries()


@router.get("/evaluation/queries/{query_id}/candidates", response_model=SearchResponse)
def evaluation_query_candidates(query_id: str, mode: str = "hybrid", top_k: int = 10):
    if mode not in {"dense", "sparse", "hybrid", "reranked"} or not 1 <= top_k <= 50:
        raise HTTPException(status_code=422, detail="Invalid retrieval mode or result count.")
    try:
        return services.evaluation_query_candidates(query_id, mode, top_k)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Evidence retrieval is unavailable.") from exc


@router.put("/evaluation/queries/{query_id}/judgments", response_model=JudgmentResponse)
def save_evaluation_judgments(query_id: str, request: JudgmentRequest):
    try:
        return services.save_evaluation_judgments(
            query_id,
            request.evidence_grades,
            complete=request.complete,
            notes=request.notes,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail="The review could not be saved.") from exc


@router.post("/evaluation/run", response_model=EvaluationJobStatus, status_code=202)
def start_evaluation(request: EvaluationRunRequest):
    if len(set(request.modes)) != len(request.modes):
        raise HTTPException(status_code=422, detail="Evaluation modes must not be duplicated.")
    try:
        return services.start_evaluation(request.modes, request.candidate_k)
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/evaluation/run", response_model=EvaluationJobStatus)
def evaluation_job_status():
    return services.evaluation_job_status()


@router.get("/gateway/providers", response_model=GatewayCatalog)
def gateway_providers():
    return services.gateway_provider_catalog()


@router.post("/gateway/chat/stream")
async def gateway_chat_stream(request: ResearchChatRequest):
    async def events():
        async for event in services.stream_research_chat(
            query=request.query,
            provider_id=request.provider_id,
            model_id=request.model_id,
            mode=request.mode,
            filters=request.filters,
            top_k=request.top_k,
            max_output_tokens=request.max_output_tokens,
            deadline_seconds=request.deadline_seconds,
        ):
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
