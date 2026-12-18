"""Typed API contracts for the retrieval workbench."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    mode: Literal["dense", "sparse", "hybrid", "reranked"] = "hybrid"
    top_k: int = Field(default=8, ge=1, le=50)
    candidate_k: int = Field(default=24, ge=1, le=200)
    filters: dict[str, Any] = Field(default_factory=dict)
    expand_context: bool = False


class Evidence(BaseModel):
    chunk_id: str
    text: str
    score: float | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    dense_rank: int | None = None
    sparse_rank: int | None = None
    fused_score: float | None = None
    rerank_score: float | None = None
    context_chunks: list[dict[str, Any]] = Field(default_factory=list)


class SearchResponse(BaseModel):
    status: Literal["ok", "empty"]
    query: str
    mode: str
    filters: dict[str, Any]
    results: list[Evidence]
    timings_ms: dict[str, float]
    snapshot_id: str | None = None
    trace_id: str | None = None
    correlation_id: str | None = None


class HealthResponse(BaseModel):
    status: str
    qdrant: str
    collection: str
    corpus_count: int | None = None
    bm25: str
    snapshot_id: str | None = None
    agent_run_store: str | None = None
    auth_enabled: bool = False
    enterprise_store: str = "disabled"
    observability_store: str = "memory"
    job_backend: str = "inline"
    rate_limit_backend: str = "off"


class EvaluationStatus(BaseModel):
    dataset_version: str
    query_count: int
    judged_query_count: int
    evidence_judgment_count: int
    quality_metrics_available: bool
    message: str


class EvaluationReport(BaseModel):
    status: str
    dataset_version: str
    coverage: dict[str, int]
    metrics: dict[str, float | None]
    caveats: list[str]
    runs: list[dict[str, Any]] = Field(default_factory=list)


class EvaluationQuery(BaseModel):
    id: str
    question: str
    category: str
    filters: dict[str, Any]
    judgment_status: str
    qrel_count: int
    draft_qrel_count: int
    judged_evidence_count: int = 0
    draft_judgment_count: int = 0
    notes: str = ""


class JudgmentRequest(BaseModel):
    evidence_grades: dict[str, int] = Field(default_factory=dict, max_length=500)
    complete: bool = False
    notes: str = Field(default="", max_length=2000)


class JudgmentResponse(BaseModel):
    id: str
    judgment_status: str
    qrel_count: int
    draft_qrel_count: int
    judgment_updated_at: str


class EvaluationRunRequest(BaseModel):
    modes: list[Literal["dense", "sparse", "hybrid", "reranked"]] = Field(
        default_factory=lambda: ["dense", "sparse", "hybrid", "reranked"], min_length=1, max_length=4
    )
    candidate_k: int = Field(default=24, ge=1, le=200)


class EvaluationJobStatus(BaseModel):
    job_id: str | None = None
    status: Literal["idle", "queued", "running", "complete", "failed"]
    started_at: str | None = None
    completed_at: str | None = None
    snapshot_id: str | None = None
    modes: list[str] = Field(default_factory=list)
    progress: dict[str, int] = Field(default_factory=lambda: {"completed": 0, "total": 0})
    error: str | None = None


class GatewayProvider(BaseModel):
    provider_id: str
    label: str
    configured_model: str
    models: list[str]
    enabled: bool
    ready: bool
    status: str
    credential_env: str | None = None


class GatewayCatalog(BaseModel):
    default_provider: str
    fallback_provider: str | None = None
    providers: list[GatewayProvider]


class ResearchChatRequest(BaseModel):
    query: str = Field(min_length=2, max_length=4000)
    provider_id: str = Field(min_length=1, max_length=30)
    model_id: str = Field(min_length=1, max_length=200)
    mode: Literal["dense", "sparse", "hybrid", "reranked"] = "hybrid"
    filters: dict[str, Any] = Field(default_factory=dict)
    top_k: int = Field(default=6, ge=1, le=12)
    max_output_tokens: int = Field(default=800, ge=32, le=4096)
    deadline_seconds: float = Field(default=120, ge=1, le=300)


class AgentCalculation(BaseModel):
    tool: Literal["calculate_growth_rate", "calculate_margin"]
    start_value: float | None = None
    end_value: float | None = None
    numerator: float | None = None
    denominator: float | None = None


class AgentScope(BaseModel):
    ticker: str = Field(min_length=1, max_length=10)
    fiscal_year: int | None = Field(default=None, ge=1900, le=2100)
    label: str = Field(default="", max_length=80)


class AgentRunRequest(BaseModel):
    workflow: Literal["research", "comparison"]
    query: str = Field(min_length=1, max_length=2000)
    scopes: list[AgentScope] = Field(default_factory=list, max_length=4)
    calculations: list[AgentCalculation] = Field(default_factory=list, max_length=4)
    provider_id: str | None = Field(default=None, max_length=30)
    model_id: str | None = Field(default=None, max_length=200)
    mode: Literal["dense", "sparse", "hybrid", "reranked"] = "hybrid"
    top_k: int = Field(default=5, ge=1, le=8)
    max_steps: int = Field(default=8, ge=1, le=12)
    deadline_seconds: int = Field(default=120, ge=1, le=300)


class AgentRunResponse(BaseModel):
    run_id: str
    workflow: str
    query: str
    status: Literal["queued", "running", "retrieving", "synthesizing", "completed", "failed", "cancelled"]
    org_id: str | None = None
    user_id: str | None = None
    trace_id: str | None = None
    correlation_id: str | None = None
    trace: list[dict[str, Any]] = Field(default_factory=list)
    evidence: list[dict[str, Any]] = Field(default_factory=list)
    calculations: list[dict[str, Any]] = Field(default_factory=list)
    answer: str = ""
    error: str | None = None
    created_at: float
    updated_at: float


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=200)


class PrincipalResponse(BaseModel):
    org_id: str
    org_slug: str
    org_name: str
    role: Literal["viewer", "analyst", "admin"]
    auth_type: Literal["jwt", "api_key", "local"]
    user_id: str | None = None
    email: str | None = None
    key_id: str | None = None


class LoginResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    principal: PrincipalResponse


class AuthMeResponse(BaseModel):
    principal: PrincipalResponse


class ApiKeyPublicResponse(BaseModel):
    key_id: str
    org_id: str
    name: str
    key_prefix: str
    role: Literal["viewer", "analyst", "admin"]
    expires_at: float | None = None
    revoked_at: float | None = None
    last_used_at: float | None = None
    created_at: float


class CreateApiKeyRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    role: Literal["viewer", "analyst", "admin"] = "analyst"
    expires_in_days: int | None = Field(default=None, ge=1, le=3650)


class CreateApiKeyResponse(BaseModel):
    key: ApiKeyPublicResponse
    raw_key: str


class RotateApiKeyResponse(BaseModel):
    revoked_key_id: str
    key: ApiKeyPublicResponse
    raw_key: str


class RevokeApiKeyResponse(BaseModel):
    key: ApiKeyPublicResponse


class PrivateDocumentResponse(BaseModel):
    document_id: str
    org_id: str
    title: str
    filename: str
    ticker: str | None = None
    doc_type: str
    checksum: str
    chunk_count: int
    status: str
    created_at: float
    updated_at: float


class CreatePrivateDocumentRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    filename: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=10, max_length=250_000)
    ticker: str | None = Field(default=None, max_length=16)
    doc_type: str = Field(default="PRIVATE_FILING", min_length=1, max_length=40)


class DeletePrivateDocumentResponse(BaseModel):
    document_id: str
    status: str
    chunks_removed: int


class QuotaStatusResponse(BaseModel):
    org_id: str
    usage_date: str
    limits: dict[str, int]
    used: dict[str, int]
    agent_run_retention_days: int


class UpdateQuotaRequest(BaseModel):
    daily_retrieval_limit: int | None = Field(default=None, ge=1, le=1_000_000)
    daily_chat_limit: int | None = Field(default=None, ge=1, le=1_000_000)
    daily_agent_run_limit: int | None = Field(default=None, ge=1, le=1_000_000)
    agent_run_retention_days: int | None = Field(default=None, ge=1, le=3650)


class PurgeRunsRequest(BaseModel):
    older_than_days: int | None = Field(default=None, ge=0, le=3650)


class PurgeRunsResponse(BaseModel):
    purged_count: int
    cutoff: str


class AuditEventResponse(BaseModel):
    event_id: str
    org_id: str | None = None
    actor_type: str
    actor_id: str
    action: str
    resource_type: str
    resource_id: str | None = None
    outcome: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: float


class TelemetrySpanResponse(BaseModel):
    span_id: str
    trace_id: str
    parent_span_id: str | None = None
    org_id: str
    name: str
    kind: str
    status: str
    duration_ms: float
    attributes: dict[str, Any] = Field(default_factory=dict)
    started_at: float
    ended_at: float


class TelemetryTraceResponse(BaseModel):
    trace_id: str
    correlation_id: str
    org_id: str
    user_id: str | None = None
    operation: str
    endpoint: str
    status: str
    error_category: str | None = None
    duration_ms: float
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost_usd: float
    retry_count: int
    fallback_used: bool
    citation_count: int
    invalid_citation_count: int
    citation_coverage: float
    evidence_count: int
    attributes: dict[str, Any] = Field(default_factory=dict)
    started_at: float
    ended_at: float


class TraceDetailResponse(BaseModel):
    trace: TelemetryTraceResponse
    spans: list[TelemetrySpanResponse]


class AlertThresholdsResponse(BaseModel):
    org_id: str
    max_p95_latency_ms: float
    max_error_rate_pct: float
    max_fallback_rate_pct: float
    min_citation_coverage_pct: float
    max_daily_cost_usd: float
    retention_days: int
    updated_at: float


class UpdateAlertThresholdsRequest(BaseModel):
    max_p95_latency_ms: float | None = Field(default=None, gt=0, le=600_000)
    max_error_rate_pct: float | None = Field(default=None, ge=0, le=100)
    max_fallback_rate_pct: float | None = Field(default=None, ge=0, le=100)
    min_citation_coverage_pct: float | None = Field(default=None, ge=0, le=100)
    max_daily_cost_usd: float | None = Field(default=None, ge=0, le=100_000)
    retention_days: int | None = Field(default=None, ge=1, le=3650)


class ActiveAlertResponse(BaseModel):
    metric: str
    severity: Literal["warning", "critical"]
    message: str
    observed_value: float
    threshold_value: float


class ObservabilitySummaryResponse(BaseModel):
    org_id: str
    window_hours: int
    total_traces: int
    error_count: int
    cancelled_count: int
    error_rate_pct: float
    fallback_count: int
    fallback_rate_pct: float
    retry_count: int
    p50_latency_ms: float
    p95_latency_ms: float
    avg_latency_ms: float
    stage_avg_ms: dict[str, float] = Field(default_factory=dict)
    input_tokens: int
    output_tokens: int
    total_tokens: int
    total_cost_usd: float
    avg_citation_coverage_pct: float
    invalid_citation_count: int
    latest_eval_metrics: dict[str, float | None] = Field(default_factory=dict)
    thresholds: AlertThresholdsResponse
    alerts: list[ActiveAlertResponse] = Field(default_factory=list)


class PurgeTelemetryRequest(BaseModel):
    older_than_days: int | None = Field(default=None, ge=0, le=3650)


class PurgeTelemetryResponse(BaseModel):
    purged_count: int
    cutoff: str
