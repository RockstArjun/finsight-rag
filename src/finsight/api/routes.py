"""Retrieval workbench and enterprise workspace API routes."""

from __future__ import annotations

import inspect
import json
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.responses import StreamingResponse

from finsight.api import auth, observability, services
from finsight.api.auth import (
    auth_enabled,
    get_current_principal,
    require_permission,
    resolve_route_principal,
)
from finsight.api.rate_limit import enforce_anon_rate_limit, enforce_rate_limit
from finsight.api.schemas import (
    AgentRunRequest,
    AgentRunResponse,
    AlertThresholdsResponse,
    ApiKeyPublicResponse,
    AuditEventResponse,
    AuthMeResponse,
    CreateApiKeyRequest,
    CreateApiKeyResponse,
    CreatePrivateDocumentRequest,
    DeletePrivateDocumentResponse,
    EvaluationJobStatus,
    EvaluationQuery,
    EvaluationReport,
    EvaluationRunRequest,
    EvaluationStatus,
    GatewayCatalog,
    HealthResponse,
    JudgmentRequest,
    JudgmentResponse,
    LoginRequest,
    LoginResponse,
    ObservabilitySummaryResponse,
    PrincipalResponse,
    PrivateDocumentResponse,
    PurgeRunsRequest,
    PurgeRunsResponse,
    PurgeTelemetryRequest,
    PurgeTelemetryResponse,
    QuotaStatusResponse,
    ResearchChatRequest,
    RevokeApiKeyResponse,
    RotateApiKeyResponse,
    SearchRequest,
    SearchResponse,
    TraceDetailResponse,
    UpdateAlertThresholdsRequest,
    UpdateQuotaRequest,
)
from finsight.enterprise.models import (
    AuthenticationError,
    AuthorizationError,
    EnterpriseStoreError,
    Principal,
    QuotaExceededError,
)

router = APIRouter()
_public = APIRouter(prefix="/api/v1")

_AUTH_PRINCIPAL = Depends(get_current_principal)
_RATE_LIMIT = Depends(enforce_rate_limit)
_ANON_RATE_LIMIT = Depends(enforce_anon_rate_limit)
_protected = APIRouter(prefix="/api/v1", dependencies=[_RATE_LIMIT])
_PERM_ADMIN_KEYS = Depends(require_permission("admin:keys"))
_PERM_DOCS_READ = Depends(require_permission("documents:read"))
_PERM_DOCS_WRITE = Depends(require_permission("documents:write"))
_PERM_DOCS_DELETE = Depends(require_permission("documents:delete"))
_PERM_ADMIN_QUOTAS = Depends(require_permission("admin:quotas"))
_PERM_ADMIN_PURGE = Depends(require_permission("admin:runs_purge"))
_PERM_ADMIN_AUDIT = Depends(require_permission("admin:audit"))
_PERM_AGENTS_WRITE = Depends(require_permission("agents:write"))
_PERM_AGENTS_READ = Depends(require_permission("agents:read"))
_PERM_RETRIEVAL_READ = Depends(require_permission("retrieval:read"))
_PERM_EVAL_READ = Depends(require_permission("evaluation:read"))
_PERM_EVAL_WRITE = Depends(require_permission("evaluation:write"))
_PERM_GATEWAY_READ = Depends(require_permission("gateway:read"))
_PERM_GATEWAY_CHAT = Depends(require_permission("gateway:chat"))
_PERM_OBS_READ = Depends(require_permission("observability:read"))
_PERM_OBS_MANAGE = Depends(require_permission("observability:manage"))


def _accepts_kwarg(fn: Any, kwarg: str) -> bool:
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return False
    return kwarg in sig.parameters or any(
        param.kind == inspect.Parameter.VAR_KEYWORD for param in sig.parameters.values()
    )


@_public.post("/auth/login", response_model=LoginResponse, dependencies=[_ANON_RATE_LIMIT])
def auth_login(request: LoginRequest) -> LoginResponse:
    svc = auth.get_enterprise_service()
    payload = svc.login(request.email, request.password)
    return LoginResponse.model_validate(payload)


@_protected.get("/auth/me", response_model=AuthMeResponse)
def auth_me(principal: Principal = _AUTH_PRINCIPAL) -> AuthMeResponse:
    resolved = resolve_route_principal(principal)
    return AuthMeResponse(principal=PrincipalResponse.model_validate(resolved.to_dict()))


@_protected.get("/admin/keys", response_model=list[ApiKeyPublicResponse])
def admin_list_keys(
    principal: Principal = _PERM_ADMIN_KEYS,
) -> list[ApiKeyPublicResponse]:
    resolved = resolve_route_principal(principal)
    keys = auth.get_enterprise_service().list_api_keys(resolved)
    return [ApiKeyPublicResponse.model_validate(item) for item in keys]


@_protected.post("/admin/keys", response_model=CreateApiKeyResponse, status_code=201)
def admin_create_key(
    request: CreateApiKeyRequest,
    principal: Principal = _PERM_ADMIN_KEYS,
) -> CreateApiKeyResponse:
    resolved = resolve_route_principal(principal)
    try:
        created = auth.get_enterprise_service().create_api_key(
            resolved,
            name=request.name,
            role=request.role,
            expires_in_days=request.expires_in_days,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return CreateApiKeyResponse.model_validate(created)


@_protected.post("/admin/keys/{key_id}/rotate", response_model=RotateApiKeyResponse)
def admin_rotate_key(
    key_id: str,
    principal: Principal = _PERM_ADMIN_KEYS,
) -> RotateApiKeyResponse:
    resolved = resolve_route_principal(principal)
    rotated = auth.get_enterprise_service().rotate_api_key(resolved, key_id)
    if rotated is None:
        raise HTTPException(status_code=404, detail="API key was not found.")
    return RotateApiKeyResponse.model_validate(rotated)


@_protected.post("/admin/keys/{key_id}/revoke", response_model=RevokeApiKeyResponse)
def admin_revoke_key(
    key_id: str,
    principal: Principal = _PERM_ADMIN_KEYS,
) -> RevokeApiKeyResponse:
    resolved = resolve_route_principal(principal)
    revoked = auth.get_enterprise_service().revoke_api_key(resolved, key_id)
    if revoked is None:
        raise HTTPException(status_code=404, detail="API key was not found.")
    return RevokeApiKeyResponse.model_validate(revoked)


@_protected.get("/admin/documents", response_model=list[PrivateDocumentResponse])
def admin_list_documents(
    principal: Principal = _PERM_DOCS_READ,
) -> list[PrivateDocumentResponse]:
    resolved = resolve_route_principal(principal)
    docs = auth.get_enterprise_service().list_documents(resolved)
    return [PrivateDocumentResponse.model_validate(doc) for doc in docs]


@_protected.post("/admin/documents", response_model=PrivateDocumentResponse, status_code=201)
def admin_create_document(
    request: CreatePrivateDocumentRequest,
    principal: Principal = _PERM_DOCS_WRITE,
) -> PrivateDocumentResponse:
    resolved = resolve_route_principal(principal)
    try:
        doc = services.ingest_private_document(
            title=request.title,
            filename=request.filename,
            content=request.content,
            ticker=request.ticker,
            doc_type=request.doc_type,
            principal=resolved,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return PrivateDocumentResponse.model_validate(doc)


@_protected.delete("/admin/documents/{document_id}", response_model=DeletePrivateDocumentResponse)
def admin_delete_document(
    document_id: str,
    principal: Principal = _PERM_DOCS_DELETE,
) -> DeletePrivateDocumentResponse:
    resolved = resolve_route_principal(principal)
    deleted = services.delete_private_document(document_id=document_id, principal=resolved)
    if deleted is None:
        raise HTTPException(status_code=404, detail="Document was not found.")
    return DeletePrivateDocumentResponse.model_validate(deleted)


@_protected.get("/admin/quotas", response_model=QuotaStatusResponse)
def admin_get_quotas(
    principal: Principal = _PERM_ADMIN_QUOTAS,
) -> QuotaStatusResponse:
    resolved = resolve_route_principal(principal)
    status = auth.get_enterprise_service().get_quota_status(resolved)
    return QuotaStatusResponse.model_validate(status)


@_protected.put("/admin/quotas", response_model=QuotaStatusResponse)
def admin_update_quotas(
    request: UpdateQuotaRequest,
    principal: Principal = _PERM_ADMIN_QUOTAS,
) -> QuotaStatusResponse:
    resolved = resolve_route_principal(principal)
    status = auth.get_enterprise_service().update_quotas(
        resolved,
        daily_retrieval_limit=request.daily_retrieval_limit,
        daily_chat_limit=request.daily_chat_limit,
        daily_agent_run_limit=request.daily_agent_run_limit,
        agent_run_retention_days=request.agent_run_retention_days,
    )
    return QuotaStatusResponse.model_validate(status)


@_protected.post("/admin/runs/purge", response_model=PurgeRunsResponse)
def admin_purge_runs(
    request: PurgeRunsRequest | None = None,
    principal: Principal = _PERM_ADMIN_PURGE,
) -> PurgeRunsResponse:
    resolved = resolve_route_principal(principal)
    older_than_days = request.older_than_days if request is not None else None
    result = services.purge_org_agent_runs(resolved, older_than_days=older_than_days)
    return PurgeRunsResponse.model_validate(result)


@_protected.get("/admin/audit", response_model=list[AuditEventResponse])
def admin_list_audit(
    limit: int = Query(default=50, ge=1, le=200),
    action: str | None = Query(default=None),
    principal: Principal = _PERM_ADMIN_AUDIT,
) -> list[AuditEventResponse]:
    resolved = resolve_route_principal(principal)
    events = auth.get_enterprise_service().list_audit_events(resolved, limit=limit, action=action)
    return [AuditEventResponse.model_validate(event) for event in events]


@_protected.get("/observability/summary", response_model=ObservabilitySummaryResponse)
def observability_summary(
    hours: int = Query(default=24, ge=1, le=720),
    principal: Principal = _PERM_OBS_READ,
) -> ObservabilitySummaryResponse:
    resolved = resolve_route_principal(principal)
    eval_metrics = services.evaluation_report().get("metrics") or {}
    payload = observability.get_observability_service().get_summary(
        resolved.org_id,
        hours=hours,
        latest_eval_metrics=eval_metrics,
    )
    return ObservabilitySummaryResponse.model_validate(payload)


@_protected.get("/observability/traces")
def observability_list_traces(
    limit: int = Query(default=50, ge=1, le=200),
    status: str | None = Query(default=None),
    operation: str | None = Query(default=None),
    correlation_id: str | None = Query(default=None),
    principal: Principal = _PERM_OBS_READ,
):
    resolved = resolve_route_principal(principal)
    return observability.get_observability_service().list_traces(
        resolved.org_id,
        limit=limit,
        status=status,
        operation=operation,
        correlation_id=correlation_id,
    )


@_protected.get("/observability/traces/{trace_id}", response_model=TraceDetailResponse)
def observability_get_trace(
    trace_id: str,
    principal: Principal = _PERM_OBS_READ,
) -> TraceDetailResponse:
    resolved = resolve_route_principal(principal)
    detail = observability.get_observability_service().get_trace_detail(resolved.org_id, trace_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Trace was not found.")
    return TraceDetailResponse.model_validate(detail)


@_protected.get("/observability/traces/{trace_id}/otlp")
def observability_get_trace_otlp(
    trace_id: str,
    principal: Principal = _PERM_OBS_READ,
):
    resolved = resolve_route_principal(principal)
    otlp = observability.get_observability_service().get_trace_otlp(resolved.org_id, trace_id)
    if otlp is None:
        raise HTTPException(status_code=404, detail="Trace was not found.")
    return otlp


@_protected.put("/observability/thresholds", response_model=AlertThresholdsResponse)
def observability_update_thresholds(
    request: UpdateAlertThresholdsRequest,
    principal: Principal = _PERM_OBS_MANAGE,
) -> AlertThresholdsResponse:
    resolved = resolve_route_principal(principal)
    updated = observability.get_observability_service().update_thresholds(
        resolved.org_id,
        max_p95_latency_ms=request.max_p95_latency_ms,
        max_error_rate_pct=request.max_error_rate_pct,
        max_fallback_rate_pct=request.max_fallback_rate_pct,
        min_citation_coverage_pct=request.min_citation_coverage_pct,
        max_daily_cost_usd=request.max_daily_cost_usd,
        retention_days=request.retention_days,
    )
    return AlertThresholdsResponse.model_validate(updated)


@_protected.post("/observability/purge", response_model=PurgeTelemetryResponse)
def observability_purge(
    request: PurgeTelemetryRequest | None = None,
    principal: Principal = _PERM_OBS_MANAGE,
) -> PurgeTelemetryResponse:
    resolved = resolve_route_principal(principal)
    older_than_days = request.older_than_days if request is not None else None
    result = observability.get_observability_service().purge_expired(
        resolved.org_id, older_than_days=older_than_days
    )
    return PurgeTelemetryResponse.model_validate(result)


@_protected.post("/agents/runs", response_model=AgentRunResponse, status_code=202)
def create_agent_run(
    request: AgentRunRequest,
    idempotency_key: str = Header(alias="Idempotency-Key"),
    principal: Principal = _PERM_AGENTS_WRITE,
):
    resolved = resolve_route_principal(principal)
    payload = request.model_dump(exclude_none=True)
    try:
        if _accepts_kwarg(services.start_agent_run, "principal"):
            result = services.start_agent_run(payload, idempotency_key, principal=resolved)
        else:
            if auth_enabled():
                raise AuthorizationError("Enterprise service hook missing principal support.")
            result = services.start_agent_run(payload, idempotency_key)
        return AgentRunResponse.model_validate(result)
    except (ValueError, PermissionError) as exc:
        if isinstance(exc, AuthorizationError):
            raise
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@_protected.get("/agents/runs/{run_id}", response_model=AgentRunResponse)
def read_agent_run(
    run_id: str,
    principal: Principal = _PERM_AGENTS_READ,
):
    resolved = resolve_route_principal(principal)
    if _accepts_kwarg(services.get_agent_run, "principal"):
        run = services.get_agent_run(run_id, principal=resolved)
    else:
        if auth_enabled():
            raise AuthorizationError("Enterprise service hook missing principal support.")
        run = services.get_agent_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Agent run was not found.")
    return AgentRunResponse.model_validate(run)


@_protected.post("/agents/runs/{run_id}/cancel", response_model=AgentRunResponse)
def stop_agent_run(
    run_id: str,
    principal: Principal = _PERM_AGENTS_WRITE,
):
    resolved = resolve_route_principal(principal)
    if _accepts_kwarg(services.cancel_agent_run, "principal"):
        run = services.cancel_agent_run(run_id, principal=resolved)
    else:
        if auth_enabled():
            raise AuthorizationError("Enterprise service hook missing principal support.")
        run = services.cancel_agent_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Agent run was not found.")
    return AgentRunResponse.model_validate(run)


@_public.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse.model_validate(services.health())


@_protected.post("/retrieval/search", response_model=SearchResponse)
def retrieval_search(
    request: SearchRequest,
    principal: Principal = _PERM_RETRIEVAL_READ,
):
    resolved = resolve_route_principal(principal)
    try:
        if _accepts_kwarg(services.search, "principal"):
            payload = services.search(
                request.query,
                request.mode,
                request.top_k,
                request.candidate_k,
                request.filters,
                request.expand_context,
                principal=resolved,
            )
        else:
            if auth_enabled():
                raise AuthorizationError("Enterprise service hook missing principal support.")
            payload = services.search(
                request.query,
                request.mode,
                request.top_k,
                request.candidate_k,
                request.filters,
                request.expand_context,
            )
        return SearchResponse.model_validate(payload)
    except (AuthenticationError, AuthorizationError, QuotaExceededError, EnterpriseStoreError):
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=503, detail={"code": "retrieval_unavailable", "message": str(exc)}
        ) from exc


@_protected.get("/evaluation/status", response_model=EvaluationStatus)
def evaluation_status(
    principal: Principal = _PERM_EVAL_READ,
):
    resolve_route_principal(principal)
    return EvaluationStatus.model_validate(services.evaluation_status())


@_protected.get("/evaluation/report", response_model=EvaluationReport)
def evaluation_report(
    principal: Principal = _PERM_EVAL_READ,
):
    resolve_route_principal(principal)
    return EvaluationReport.model_validate(services.evaluation_report())


@_protected.get("/evaluation/queries", response_model=list[EvaluationQuery])
def evaluation_queries(
    principal: Principal = _PERM_EVAL_READ,
):
    resolve_route_principal(principal)
    return services.evaluation_queries()


@_protected.get("/evaluation/queries/{query_id}/candidates", response_model=SearchResponse)
def evaluation_query_candidates(
    query_id: str,
    mode: str = "hybrid",
    top_k: int = 10,
    principal: Principal = _PERM_EVAL_READ,
):
    resolved = resolve_route_principal(principal)
    if mode not in {"dense", "sparse", "hybrid", "reranked"} or not 1 <= top_k <= 50:
        raise HTTPException(status_code=422, detail="Invalid retrieval mode or result count.")
    try:
        if _accepts_kwarg(services.evaluation_query_candidates, "principal"):
            return services.evaluation_query_candidates(
                query_id, mode, top_k, principal=resolved
            )
        return services.evaluation_query_candidates(query_id, mode, top_k)
    except (AuthenticationError, AuthorizationError, QuotaExceededError, EnterpriseStoreError):
        raise
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Evidence retrieval is unavailable.") from exc


@_protected.put("/evaluation/queries/{query_id}/judgments", response_model=JudgmentResponse)
def save_evaluation_judgments(
    query_id: str,
    request: JudgmentRequest,
    principal: Principal = _PERM_EVAL_WRITE,
):
    resolved = resolve_route_principal(principal)
    try:
        if _accepts_kwarg(services.save_evaluation_judgments, "principal"):
            return services.save_evaluation_judgments(
                query_id,
                request.evidence_grades,
                complete=request.complete,
                notes=request.notes,
                principal=resolved,
            )
        return services.save_evaluation_judgments(
            query_id,
            request.evidence_grades,
            complete=request.complete,
            notes=request.notes,
        )
    except (AuthenticationError, AuthorizationError, QuotaExceededError, EnterpriseStoreError):
        raise
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail="The review could not be saved.") from exc


@_protected.post("/evaluation/run", response_model=EvaluationJobStatus, status_code=202)
def start_evaluation(
    request: EvaluationRunRequest,
    principal: Principal = _PERM_EVAL_WRITE,
):
    resolved = resolve_route_principal(principal)
    if len(set(request.modes)) != len(request.modes):
        raise HTTPException(status_code=422, detail="Evaluation modes must not be duplicated.")
    try:
        if _accepts_kwarg(services.start_evaluation, "principal"):
            return services.start_evaluation(request.modes, request.candidate_k, principal=resolved)
        return services.start_evaluation(request.modes, request.candidate_k)
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@_protected.get("/evaluation/run", response_model=EvaluationJobStatus)
def evaluation_job_status(
    principal: Principal = _PERM_EVAL_READ,
):
    resolve_route_principal(principal)
    return services.evaluation_job_status()


@_protected.get("/gateway/providers", response_model=GatewayCatalog)
def gateway_providers(
    principal: Principal = _PERM_GATEWAY_READ,
):
    resolve_route_principal(principal)
    return services.gateway_provider_catalog()


@_protected.post("/gateway/chat/stream")
async def gateway_chat_stream(
    request: ResearchChatRequest,
    principal: Principal = _PERM_GATEWAY_CHAT,
):
    resolved = resolve_route_principal(principal)
    # Enforce quota eagerly before opening the SSE stream so 429 is returned cleanly.
    if _accepts_kwarg(services.prepare_research_chat, "principal"):
        services.prepare_research_chat(principal=resolved)

    async def events():
        kwargs: dict[str, Any] = {
            "query": request.query,
            "provider_id": request.provider_id,
            "model_id": request.model_id,
            "mode": request.mode,
            "filters": request.filters,
            "top_k": request.top_k,
            "max_output_tokens": request.max_output_tokens,
            "deadline_seconds": request.deadline_seconds,
        }
        if _accepts_kwarg(services.stream_research_chat, "principal"):
            kwargs["principal"] = resolved
        async for event in services.stream_research_chat(**kwargs):
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


router.include_router(_public)
router.include_router(_protected)
