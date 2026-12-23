"""Retrieval workbench and enterprise workspace API routes."""

from __future__ import annotations

import inspect
import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, Path, Query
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
    CorpusOverviewResponse,
    CreateApiKeyRequest,
    CreateApiKeyResponse,
    CreatePrivateDocumentRequest,
    DeletePrivateDocumentResponse,
    ErrorResponse,
    EvaluationJobStatus,
    EvaluationQuery,
    EvaluationReport,
    EvaluationRunRequest,
    EvaluationStatus,
    FaithfulnessRequest,
    FaithfulnessResponse,
    GatewayCatalog,
    HealthResponse,
    JudgmentRequest,
    JudgmentResponse,
    LoginRequest,
    LoginResponse,
    ObservabilitySummaryResponse,
    OtlpTraceExportResponse,
    PrincipalResponse,
    PrivateDocumentResponse,
    PurgeRunsRequest,
    PurgeRunsResponse,
    PurgeTelemetryRequest,
    PurgeTelemetryResponse,
    QuotaStatusResponse,
    ResearchChatRequest,
    RetrievalCacheStatsResponse,
    RevokeApiKeyResponse,
    RotateApiKeyResponse,
    SearchRequest,
    SearchResponse,
    TelemetryTraceResponse,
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


def _retrieval_error_detail(exc: Exception) -> str:
    msg = str(exc)
    lower = msg.lower()
    if isinstance(exc, ConnectionError) or "ollama" in lower or "connection refused" in lower:
        return (
            "Dense embeddings require Ollama (bge-m3) running on the host. "
            "Start Ollama ('ollama serve') or switch retrieval mode to BM25 (sparse) to run offline."
        )
    return "Evidence retrieval is unavailable."


@_public.post(
    "/auth/login",
    response_model=LoginResponse,
    dependencies=[_ANON_RATE_LIMIT],
    tags=["Authentication"],
    operation_id="authLogin",
    summary="Exchange credentials for a JWT access token",
    description=(
        "Authenticates an enterprise user via email and password and issues a signed JWT bearer token.\n\n"
        "**Authentication:** Public endpoint (anonymous per-IP rate limiting applies)."
    ),
)
def auth_login(request: LoginRequest) -> LoginResponse:
    svc = auth.get_enterprise_service()
    payload = svc.login(request.email, request.password)
    return LoginResponse.model_validate(payload)


@_protected.get(
    "/auth/me",
    response_model=AuthMeResponse,
    tags=["Authentication"],
    operation_id="authGetCurrentPrincipal",
    summary="Inspect active caller principal and tenant context",
    description=(
        "Returns the resolved organization, role, authentication type, and actor metadata for the active token or API key.\n\n"
        "**Required permission:** Any authenticated principal."
    ),
)
def auth_me(principal: Principal = _AUTH_PRINCIPAL) -> AuthMeResponse:
    resolved = resolve_route_principal(principal)
    return AuthMeResponse(principal=PrincipalResponse.model_validate(resolved.to_dict()))


@_protected.get(
    "/admin/keys",
    response_model=list[ApiKeyPublicResponse],
    tags=["Enterprise Admin — Keys & Quotas"],
    operation_id="adminListApiKeys",
    summary="List tenant API keys",
    description=(
        "Returns non-secret metadata (`key_prefix`, role, timestamps, revocation state) for all API keys in the caller's organization.\n\n"
        "**Required permission:** `admin:keys`"
    ),
)
def admin_list_keys(
    principal: Principal = _PERM_ADMIN_KEYS,
) -> list[ApiKeyPublicResponse]:
    resolved = resolve_route_principal(principal)
    keys = auth.get_enterprise_service().list_api_keys(resolved)
    return [ApiKeyPublicResponse.model_validate(item) for item in keys]


@_protected.post(
    "/admin/keys",
    response_model=CreateApiKeyResponse,
    status_code=201,
    tags=["Enterprise Admin — Keys & Quotas"],
    operation_id="adminCreateApiKey",
    summary="Provision a new tenant API key",
    description=(
        "Creates an `fs_live_...` API key scoped to the caller's organization. The raw secret is returned once at creation.\n\n"
        "**Required permission:** `admin:keys`"
    ),
    responses={
        422: {"model": ErrorResponse, "description": "Invalid API key name, role, or expiration."},
    },
)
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


@_protected.post(
    "/admin/keys/{key_id}/rotate",
    response_model=RotateApiKeyResponse,
    tags=["Enterprise Admin — Keys & Quotas"],
    operation_id="adminRotateApiKey",
    summary="Rotate an existing API key",
    description=(
        "Revokes the specified API key and immediately issues a replacement key with the same role inside the caller's organization.\n\n"
        "**Required permission:** `admin:keys`"
    ),
    responses={
        404: {"model": ErrorResponse, "description": "API key was not found in the caller's organization."},
    },
)
def admin_rotate_key(
    key_id: Annotated[str, Path(description="Unique identifier of the API key to rotate.")],
    principal: Principal = _PERM_ADMIN_KEYS,
) -> RotateApiKeyResponse:
    resolved = resolve_route_principal(principal)
    rotated = auth.get_enterprise_service().rotate_api_key(resolved, key_id)
    if rotated is None:
        raise HTTPException(status_code=404, detail="API key was not found.")
    return RotateApiKeyResponse.model_validate(rotated)


@_protected.post(
    "/admin/keys/{key_id}/revoke",
    response_model=RevokeApiKeyResponse,
    tags=["Enterprise Admin — Keys & Quotas"],
    operation_id="adminRevokeApiKey",
    summary="Revoke a tenant API key",
    description=(
        "Immediately revokes an active API key so subsequent requests using it fail with HTTP 401.\n\n"
        "**Required permission:** `admin:keys`"
    ),
    responses={
        404: {"model": ErrorResponse, "description": "API key was not found in the caller's organization."},
    },
)
def admin_revoke_key(
    key_id: Annotated[str, Path(description="Unique identifier of the API key to revoke.")],
    principal: Principal = _PERM_ADMIN_KEYS,
) -> RevokeApiKeyResponse:
    resolved = resolve_route_principal(principal)
    revoked = auth.get_enterprise_service().revoke_api_key(resolved, key_id)
    if revoked is None:
        raise HTTPException(status_code=404, detail="API key was not found.")
    return RevokeApiKeyResponse.model_validate(revoked)


@_protected.get(
    "/admin/documents",
    response_model=list[PrivateDocumentResponse],
    tags=["Enterprise Admin — Private Documents"],
    operation_id="adminListPrivateDocuments",
    summary="List tenant-isolated private documents",
    description=(
        "Returns metadata and indexing status for private documents uploaded by the caller's organization.\n\n"
        "**Required permission:** `documents:read`"
    ),
)
def admin_list_documents(
    principal: Principal = _PERM_DOCS_READ,
) -> list[PrivateDocumentResponse]:
    resolved = resolve_route_principal(principal)
    docs = auth.get_enterprise_service().list_documents(resolved)
    return [PrivateDocumentResponse.model_validate(doc) for doc in docs]


@_protected.post(
    "/admin/documents",
    response_model=PrivateDocumentResponse,
    status_code=201,
    tags=["Enterprise Admin — Private Documents"],
    operation_id="adminCreatePrivateDocument",
    summary="Ingest and index a private tenant document",
    description=(
        "Chunks, embeds, and indexes a private filing or research memo scoped strictly to the caller's `org_id` in Qdrant and BM25.\n\n"
        "**Required permission:** `documents:write`"
    ),
    responses={
        422: {"model": ErrorResponse, "description": "Invalid or duplicate document payload."},
    },
)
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


@_protected.delete(
    "/admin/documents/{document_id}",
    response_model=DeletePrivateDocumentResponse,
    tags=["Enterprise Admin — Private Documents"],
    operation_id="adminDeletePrivateDocument",
    summary="Delete a private document and its indexed chunks",
    description=(
        "Removes a tenant private document along with all of its indexed Qdrant points and BM25 passages.\n\n"
        "**Required permission:** `documents:delete`"
    ),
    responses={
        404: {"model": ErrorResponse, "description": "Document was not found in the caller's organization."},
    },
)
def admin_delete_document(
    document_id: Annotated[str, Path(description="Unique identifier of the private document.")],
    principal: Principal = _PERM_DOCS_DELETE,
) -> DeletePrivateDocumentResponse:
    resolved = resolve_route_principal(principal)
    deleted = services.delete_private_document(document_id=document_id, principal=resolved)
    if deleted is None:
        raise HTTPException(status_code=404, detail="Document was not found.")
    return DeletePrivateDocumentResponse.model_validate(deleted)


@_protected.get(
    "/admin/quotas",
    response_model=QuotaStatusResponse,
    tags=["Enterprise Admin — Keys & Quotas"],
    operation_id="adminGetQuotas",
    summary="Inspect daily organization usage and quotas",
    description=(
        "Returns configured daily retrieval/chat/agent run limits, today's consumed counts, and run retention days.\n\n"
        "**Required permission:** `admin:quotas`"
    ),
)
def admin_get_quotas(
    principal: Principal = _PERM_ADMIN_QUOTAS,
) -> QuotaStatusResponse:
    resolved = resolve_route_principal(principal)
    status = auth.get_enterprise_service().get_quota_status(resolved)
    return QuotaStatusResponse.model_validate(status)


@_protected.put(
    "/admin/quotas",
    response_model=QuotaStatusResponse,
    tags=["Enterprise Admin — Keys & Quotas"],
    operation_id="adminUpdateQuotas",
    summary="Update daily organization quotas and retention",
    description=(
        "Partially or completely updates the caller organization's daily retrieval, chat, agent run, and retention ceilings.\n\n"
        "**Required permission:** `admin:quotas`"
    ),
)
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


@_protected.post(
    "/admin/runs/purge",
    response_model=PurgeRunsResponse,
    tags=["Enterprise Admin — Keys & Quotas"],
    operation_id="adminPurgeAgentRuns",
    summary="Purge expired agent runs",
    description=(
        "Deletes historical agent run records belonging to the caller's organization older than the requested or configured retention cutoff.\n\n"
        "**Required permission:** `admin:runs_purge`"
    ),
)
def admin_purge_runs(
    request: PurgeRunsRequest | None = None,
    principal: Principal = _PERM_ADMIN_PURGE,
) -> PurgeRunsResponse:
    resolved = resolve_route_principal(principal)
    older_than_days = request.older_than_days if request is not None else None
    result = services.purge_org_agent_runs(resolved, older_than_days=older_than_days)
    return PurgeRunsResponse.model_validate(result)


@_protected.get(
    "/admin/audit",
    response_model=list[AuditEventResponse],
    tags=["Enterprise Admin — Keys & Quotas"],
    operation_id="adminListAuditEvents",
    summary="Query tenant security audit log",
    description=(
        "Returns recent redacted audit events (authentication, key lifecycle, document changes, quota updates) for the caller's organization.\n\n"
        "**Required permission:** `admin:audit`"
    ),
)
def admin_list_audit(
    limit: Annotated[int, Query(ge=1, le=200, description="Maximum number of audit events to return.")] = 50,
    action: Annotated[str | None, Query(description="Optional action filter (e.g. `api_key.created`).")] = None,
    principal: Principal = _PERM_ADMIN_AUDIT,
) -> list[AuditEventResponse]:
    resolved = resolve_route_principal(principal)
    events = auth.get_enterprise_service().list_audit_events(resolved, limit=limit, action=action)
    return [AuditEventResponse.model_validate(event) for event in events]


@_protected.get(
    "/observability/summary",
    response_model=ObservabilitySummaryResponse,
    tags=["Observability & Telemetry"],
    operation_id="observabilityGetSummary",
    summary="Get tenant latency, cost, and SLA summary",
    description=(
        "Aggregates P50/P95 latency, error/fallback rates, token usage, USD cost, citation coverage, and evaluated alert conditions over the requested lookback window.\n\n"
        "**Required permission:** `observability:read`"
    ),
)
def observability_summary(
    hours: Annotated[int, Query(ge=1, le=720, description="Lookback aggregation window in hours (1-720).")] = 24,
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


@_protected.get(
    "/observability/traces",
    response_model=list[TelemetryTraceResponse],
    tags=["Observability & Telemetry"],
    operation_id="observabilityListTraces",
    summary="List recent telemetry traces",
    description=(
        "Filters execution traces for the caller's organization by status, operation name, or correlation ID.\n\n"
        "**Required permission:** `observability:read`"
    ),
)
def observability_list_traces(
    limit: Annotated[int, Query(ge=1, le=200, description="Maximum number of traces to return.")] = 50,
    status: Annotated[str | None, Query(description="Filter by trace status (`ok`, `error`, `cancelled`).")] = None,
    operation: Annotated[str | None, Query(description="Filter by operation name (e.g. `retrieval.search`).")] = None,
    correlation_id: Annotated[str | None, Query(description="Filter by `X-Correlation-ID` value.")] = None,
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


@_protected.get(
    "/observability/traces/{trace_id}",
    response_model=TraceDetailResponse,
    tags=["Observability & Telemetry"],
    operation_id="observabilityGetTrace",
    summary="Get full trace and child spans",
    description=(
        "Returns a single trace record along with all child retrieval, LLM, tool, and citation spans.\n\n"
        "**Required permission:** `observability:read`"
    ),
    responses={
        404: {"model": ErrorResponse, "description": "Trace was not found in the caller's organization."},
    },
)
def observability_get_trace(
    trace_id: Annotated[str, Path(description="Unique trace identifier.")],
    principal: Principal = _PERM_OBS_READ,
) -> TraceDetailResponse:
    resolved = resolve_route_principal(principal)
    detail = observability.get_observability_service().get_trace_detail(resolved.org_id, trace_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Trace was not found.")
    return TraceDetailResponse.model_validate(detail)


@_protected.get(
    "/observability/traces/{trace_id}/otlp",
    response_model=OtlpTraceExportResponse,
    tags=["Observability & Telemetry"],
    operation_id="observabilityGetTraceOtlp",
    summary="Export trace in OpenTelemetry OTLP JSON format",
    description=(
        "Serializes a stored trace and its child spans into a standard OpenTelemetry `resourceSpans` JSON document.\n\n"
        "**Required permission:** `observability:read`"
    ),
    responses={
        404: {"model": ErrorResponse, "description": "Trace was not found in the caller's organization."},
    },
)
def observability_get_trace_otlp(
    trace_id: Annotated[str, Path(description="Unique trace identifier to export.")],
    principal: Principal = _PERM_OBS_READ,
):
    resolved = resolve_route_principal(principal)
    otlp = observability.get_observability_service().get_trace_otlp(resolved.org_id, trace_id)
    if otlp is None:
        raise HTTPException(status_code=404, detail="Trace was not found.")
    return otlp


@_protected.put(
    "/observability/thresholds",
    response_model=AlertThresholdsResponse,
    tags=["Observability & Telemetry"],
    operation_id="observabilityUpdateThresholds",
    summary="Configure SLA alert thresholds and telemetry retention",
    description=(
        "Updates latency, error rate, fallback rate, citation coverage, daily USD cost, and retention thresholds for the caller's organization.\n\n"
        "**Required permission:** `observability:manage`"
    ),
)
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


@_protected.post(
    "/observability/purge",
    response_model=PurgeTelemetryResponse,
    tags=["Observability & Telemetry"],
    operation_id="observabilityPurgeTelemetry",
    summary="Purge expired telemetry traces and spans",
    description=(
        "Deletes historical trace and span telemetry belonging to the caller's organization older than the specified or configured retention cutoff.\n\n"
        "**Required permission:** `observability:manage`"
    ),
)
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


@_protected.post(
    "/agents/runs",
    response_model=AgentRunResponse,
    status_code=202,
    tags=["Agent Runtime"],
    operation_id="agentsCreateRun",
    summary="Submit an idempotent agent research or comparison run",
    description=(
        "Queues a durable multi-step `research` or `comparison` workflow dispatched via Redis/worker or inline execution. Supply `Idempotency-Key` to prevent duplicate executions on client retries.\n\n"
        "**Required permission:** `agents:write`"
    ),
    responses={
        422: {"model": ErrorResponse, "description": "Invalid workflow parameters or unauthorized tool selection."},
    },
)
def create_agent_run(
    request: AgentRunRequest,
    idempotency_key: Annotated[
        str,
        Header(
            alias="Idempotency-Key",
            description="Client-generated idempotency key guaranteeing at-most-once run creation.",
        ),
    ],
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


@_protected.get(
    "/agents/runs/{run_id}",
    response_model=AgentRunResponse,
    tags=["Agent Runtime"],
    operation_id="agentsGetRun",
    summary="Poll agent run state, trace, evidence, and synthesis",
    description=(
        "Fetches the current status (`queued`, `running`, `retrieving`, `synthesizing`, `completed`, `failed`, `cancelled`), execution steps, retrieved evidence, financial calculations, and final cited answer.\n\n"
        "**Required permission:** `agents:read`"
    ),
    responses={
        404: {"model": ErrorResponse, "description": "Agent run was not found in the caller's organization."},
    },
)
def read_agent_run(
    run_id: Annotated[str, Path(description="Unique identifier of the agent run.")],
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


@_protected.post(
    "/agents/runs/{run_id}/cancel",
    response_model=AgentRunResponse,
    tags=["Agent Runtime"],
    operation_id="agentsCancelRun",
    summary="Cancel an in-flight or queued agent run",
    description=(
        "Marks a queued or running agent execution as `cancelled` so workers halt subsequent steps.\n\n"
        "**Required permission:** `agents:write`"
    ),
    responses={
        404: {"model": ErrorResponse, "description": "Agent run was not found in the caller's organization."},
    },
)
def stop_agent_run(
    run_id: Annotated[str, Path(description="Unique identifier of the agent run to cancel.")],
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


@_public.get(
    "/health",
    response_model=HealthResponse,
    tags=["System & Health"],
    operation_id="systemHealth",
    summary="Check service readiness and backing stores",
    description=(
        "Public health probe reporting Qdrant, BM25 snapshot state, PostgreSQL repositories, auth mode, async job queue backend, and rate-limiter backend."
    ),
)
def health():
    return HealthResponse.model_validate(services.health())


@_protected.get(
    "/retrieval/corpus",
    response_model=CorpusOverviewResponse,
    tags=["Retrieval"],
    operation_id="retrievalGetCorpus",
    summary="Inspect visible corpus facets and sample chunks",
    description=(
        "Returns indexed chunk counts broken down by ticker, filing form (`10-K`, `10-Q`), and `prose` vs `table` chunks, alongside filtered passage previews scoped cleanly to the caller organization.\n\n"
        "**Required permission:** `retrieval:read`"
    ),
)
def retrieval_corpus(
    ticker: Annotated[str | None, Query(description="Filter sample chunks by equity ticker.")] = None,
    doc_type: Annotated[
        str | None, Query(description="Filter sample chunks by filing form (e.g. `10-K`).")
    ] = None,
    chunk_type: Annotated[
        str | None, Query(description="Filter sample chunks by chunk type (`prose` or `table`).")
    ] = None,
    limit: Annotated[
        int, Query(ge=1, le=25, description="Maximum number of chunk previews returned (1-25).")
    ] = 12,
    principal: Principal = _PERM_RETRIEVAL_READ,
) -> CorpusOverviewResponse:
    resolved = resolve_route_principal(principal)
    if chunk_type is not None and chunk_type.strip().lower() not in {"prose", "table"}:
        raise HTTPException(status_code=422, detail="chunk_type must be 'prose' or 'table'.")
    payload = services.retrieval_corpus_overview(
        ticker=ticker,
        doc_type=doc_type,
        chunk_type=chunk_type,
        limit=limit,
        principal=resolved,
    )
    return CorpusOverviewResponse.model_validate(payload)


@_protected.post(
    "/retrieval/search",
    response_model=SearchResponse,
    tags=["Retrieval"],
    operation_id="retrievalSearch",
    summary="Search SEC filings and tenant documents",
    description=(
        "Executes dense vector, sparse BM25, Reciprocal Rank Fusion hybrid, or cross-encoder reranked retrieval with metadata filtering and optional neighbor context expansion.\n\n"
        "**Required permission:** `retrieval:read`"
    ),
)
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
        detail_msg = _retrieval_error_detail(exc)
        if detail_msg == "Evidence retrieval is unavailable.":
            detail_msg = str(exc)
        raise HTTPException(
            status_code=503, detail={"code": "retrieval_unavailable", "message": detail_msg}
        ) from exc


@_protected.get(
    "/retrieval/cache/stats",
    response_model=RetrievalCacheStatsResponse,
    tags=["Retrieval"],
    operation_id="retrievalGetCacheStats",
    summary="Inspect tenant-scoped retrieval & embedding cache telemetry",
    description=(
        "Returns hit/miss counters, cache backend (`redis`, `memory`, or `off`), and estimated latency saved across query embeddings and search snapshots.\n\n"
        "**Required permission:** `retrieval:read`"
    ),
)
def retrieval_cache_stats(
    principal: Principal = _PERM_RETRIEVAL_READ,
) -> RetrievalCacheStatsResponse:
    resolve_route_principal(principal)
    return RetrievalCacheStatsResponse.model_validate(services.retrieval_cache_stats())


@_protected.get(
    "/evaluation/status",
    response_model=EvaluationStatus,
    tags=["Evaluation & Review"],
    operation_id="evaluationGetStatus",
    summary="Get benchmark judgment coverage status",
    description=(
        "Reports dataset version, judged query counts, total evidence qrels, and whether quality metrics are statistically populated.\n\n"
        "**Required permission:** `evaluation:read`"
    ),
)
def evaluation_status(
    principal: Principal = _PERM_EVAL_READ,
):
    resolve_route_principal(principal)
    return EvaluationStatus.model_validate(services.evaluation_status())


@_protected.get(
    "/evaluation/report",
    response_model=EvaluationReport,
    tags=["Evaluation & Review"],
    operation_id="evaluationGetReport",
    summary="Get latest retrieval benchmark report",
    description=(
        "Returns aggregate Recall@K, MRR, NDCG@K, latency metrics, caveats, and per-mode evaluation run snapshots.\n\n"
        "**Required permission:** `evaluation:read`"
    ),
)
def evaluation_report(
    principal: Principal = _PERM_EVAL_READ,
):
    resolve_route_principal(principal)
    return EvaluationReport.model_validate(services.evaluation_report())


@_protected.post(
    "/evaluation/faithfulness",
    response_model=FaithfulnessResponse,
    tags=["Evaluation & Review"],
    operation_id="evaluationVerifyFaithfulness",
    summary="Audit claim citations and financial numbers against retrieved evidence",
    description=(
        "Deterministically verifies every inline `[ID chunk_id]` marker and normalizes financial scales (`$391.0B` vs `391,035 million`) sentence-by-sentence to detect unsupported claims and silent numeric hallucinations.\n\n"
        "**Required permission:** `evaluation:read`"
    ),
)
def evaluation_faithfulness(
    request: FaithfulnessRequest,
    principal: Principal = _PERM_EVAL_READ,
) -> FaithfulnessResponse:
    resolve_route_principal(principal)
    result = services.evaluate_faithfulness_service(
        request.answer,
        [item.model_dump() for item in request.evidence],
    )
    return FaithfulnessResponse.model_validate(result)


@_protected.get(
    "/evaluation/queries",
    response_model=list[EvaluationQuery],
    tags=["Evaluation & Review"],
    operation_id="evaluationListQueries",
    summary="List benchmark evaluation queries",
    description=(
        "Lists all gold benchmark queries along with filter constraints and human evidence-grading progress.\n\n"
        "**Required permission:** `evaluation:read`"
    ),
)
def evaluation_queries(
    principal: Principal = _PERM_EVAL_READ,
):
    resolve_route_principal(principal)
    return services.evaluation_queries()


@_protected.get(
    "/evaluation/queries/{query_id}/candidates",
    response_model=SearchResponse,
    tags=["Evaluation & Review"],
    operation_id="evaluationGetQueryCandidates",
    summary="Retrieve candidate passages for human relevance grading",
    description=(
        "Runs retrieval for a specific benchmark query so reviewers can assign 0-3 evidence relevance grades.\n\n"
        "**Required permission:** `evaluation:read`"
    ),
    responses={
        404: {"model": ErrorResponse, "description": "Evaluation query ID was not found."},
        422: {"model": ErrorResponse, "description": "Invalid retrieval mode or top_k value."},
    },
)
def evaluation_query_candidates(
    query_id: Annotated[str, Path(description="Benchmark query identifier.")],
    mode: Annotated[
        str,
        Query(description="Retrieval strategy (`dense`, `sparse`, `hybrid`, or `reranked`)."),
    ] = "hybrid",
    top_k: Annotated[int, Query(description="Number of candidate passages returned (1-50).")] = 10,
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
        raise HTTPException(status_code=503, detail=_retrieval_error_detail(exc)) from exc


@_protected.put(
    "/evaluation/queries/{query_id}/judgments",
    response_model=JudgmentResponse,
    tags=["Evaluation & Review"],
    operation_id="evaluationSaveJudgments",
    summary="Save human relevance judgments for a benchmark query",
    description=(
        "Persists graded chunk relevance scores (`0-3`) as draft or completed qrels used to compute Recall/MRR/NDCG.\n\n"
        "**Required permission:** `evaluation:write`"
    ),
    responses={
        404: {"model": ErrorResponse, "description": "Evaluation query ID was not found."},
        422: {"model": ErrorResponse, "description": "Invalid chunk grade payload."},
    },
)
def save_evaluation_judgments(
    query_id: Annotated[str, Path(description="Benchmark query identifier.")],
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


@_protected.post(
    "/evaluation/run",
    response_model=EvaluationJobStatus,
    status_code=202,
    tags=["Evaluation & Review"],
    operation_id="evaluationStartRun",
    summary="Start an asynchronous retrieval evaluation job",
    description=(
        "Launches a background benchmark run across the requested retrieval strategies (`dense`, `sparse`, `hybrid`, `reranked`).\n\n"
        "**Required permission:** `evaluation:write`"
    ),
    responses={
        409: {"model": ErrorResponse, "description": "An evaluation job is already queued or running."},
        422: {"model": ErrorResponse, "description": "Duplicate evaluation modes specified."},
    },
)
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


@_protected.get(
    "/evaluation/run",
    response_model=EvaluationJobStatus,
    tags=["Evaluation & Review"],
    operation_id="evaluationGetRunStatus",
    summary="Poll background evaluation job progress",
    description=(
        "Returns current job state (`idle`, `queued`, `running`, `complete`, `failed`) and completed query progress counters.\n\n"
        "**Required permission:** `evaluation:read`"
    ),
)
def evaluation_job_status(
    principal: Principal = _PERM_EVAL_READ,
):
    resolve_route_principal(principal)
    return services.evaluation_job_status()


@_protected.get(
    "/gateway/providers",
    response_model=GatewayCatalog,
    tags=["AI Research Gateway"],
    operation_id="gatewayListProviders",
    summary="Inspect configured LLM providers and readiness",
    description=(
        "Lists available LLM providers (Ollama, OpenAI, Anthropic, Gemini), default/fallback routing, configured models, and credential readiness.\n\n"
        "**Required permission:** `gateway:read`"
    ),
)
def gateway_providers(
    principal: Principal = _PERM_GATEWAY_READ,
):
    resolve_route_principal(principal)
    return services.gateway_provider_catalog()


@_protected.post(
    "/gateway/chat/stream",
    tags=["AI Research Gateway"],
    operation_id="gatewayStreamResearchChat",
    summary="Stream grounded research synthesis over SSE",
    description=(
        "Retrieves ranked filing evidence, enforces daily org chat quotas eagerly before opening the stream, and emits `text/event-stream` JSON frames (`evidence`, `delta`, `citations`, `done`, or `error`) with automatic provider fallback.\n\n"
        "**Required permission:** `gateway:chat`"
    ),
    responses={
        200: {
            "description": "Server-Sent Events stream of retrieval evidence, token deltas, citations, and usage telemetry.",
            "content": {
                "text/event-stream": {
                    "schema": {"type": "string"},
                    "example": (
                        'data: {"type":"evidence","results":[{"chunk_id":"aapl-10k-2024-c0182"}]}\n\n'
                        'data: {"type":"delta","text":"Apple Services revenue rose 13% YoY [aapl-10k-2024-c0182]."}\n\n'
                        'data: {"type":"done","usage":{"total_tokens":412},"cost_usd":0.0}\n\n'
                    ),
                }
            },
        }
    },
)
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
