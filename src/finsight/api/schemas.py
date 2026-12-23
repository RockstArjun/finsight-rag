"""Typed API contracts for the retrieval workbench and enterprise platform."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ErrorResponse(BaseModel):
    """Standard error payload returned for client, authentication, or service failures."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"detail": "Authentication credentials were not provided."}
        }
    )

    detail: str | dict[str, Any] = Field(
        description="Human-readable error explanation or structured error code object."
    )


class QuotaExceededErrorResponse(BaseModel):
    """Error payload returned when a tenant exceeds its configured daily quota."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "detail": "Daily retrieval quota exceeded.",
                "metric": "daily_retrieval_limit",
                "limit": 1000,
            }
        }
    )

    detail: str = Field(description="Quota enforcement explanation.")
    metric: str = Field(description="Identifier of the exceeded daily quota bucket.")
    limit: int = Field(description="Configured daily ceiling for the organization.")


class RateLimitErrorResponse(BaseModel):
    """Error payload returned when a caller exceeds the per-minute request ceiling."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "detail": "Rate limit exceeded. Retry after 42 seconds.",
                "limit": 60,
                "retry_after_seconds": 42,
            }
        }
    )

    detail: str = Field(description="Rate limit explanation including retry guidance.")
    limit: int = Field(description="Configured requests-per-minute ceiling.")
    retry_after_seconds: int = Field(description="Seconds until the current window resets.")


class OtlpTraceExportResponse(BaseModel):
    """OpenTelemetry Protocol (OTLP) JSON export for a single traced operation."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "resourceSpans": [
                    {
                        "resource": {
                            "attributes": [
                                {"key": "service.name", "value": {"stringValue": "finsight-api"}}
                            ]
                        },
                        "scopeSpans": [],
                    }
                ]
            }
        }
    )

    resourceSpans: list[dict[str, Any]] = Field(
        description="OTLP resource span collection formatted for Jaeger or OTel Collectors."
    )


class SearchRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "query": "Compare Apple Services gross margin trend in FY2024 vs FY2023",
                "mode": "hybrid",
                "top_k": 8,
                "candidate_k": 24,
                "filters": {"ticker": "AAPL", "form": "10-K", "fiscal_year": 2024},
                "expand_context": True,
            }
        }
    )

    query: str = Field(
        min_length=1,
        max_length=4000,
        description="Natural-language financial research question or keyword query.",
    )
    mode: Literal["dense", "sparse", "hybrid", "reranked"] = Field(
        default="hybrid",
        description="Retrieval strategy: semantic dense, BM25 sparse, RRF hybrid, or cross-encoder reranked.",
    )
    top_k: int = Field(
        default=8,
        ge=1,
        le=50,
        description="Maximum number of ranked evidence chunks returned.",
    )
    candidate_k: int = Field(
        default=24,
        ge=1,
        le=200,
        description="First-stage candidate depth passed to fusion or reranking.",
    )
    filters: dict[str, Any] = Field(
        default_factory=dict,
        description="Optional metadata filters (e.g. ticker, form, fiscal_year, section, doc_type).",
    )
    expand_context: bool = Field(
        default=False,
        description="When true, attaches neighboring chunks around each matched filing passage.",
    )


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
    cache_hit: bool = False
    trace_id: str | None = None
    correlation_id: str | None = None


class CorpusFacetCount(BaseModel):
    """Aggregated facet label and chunk count visible to the active caller."""

    value: str = Field(description="Distinct facet value (e.g. AAPL, 10-K, prose, table).")
    count: int = Field(ge=0, description="Number of visible chunks matching this value.")


class CorpusChunkSample(BaseModel):
    """Preview of an indexed prose or table chunk inside the active snapshot."""

    chunk_id: str = Field(description="Deterministic chunk identifier aligned across Qdrant and BM25.")
    text_preview: str = Field(description="Truncated plain-text preview (up to 420 characters).")
    token_estimate: int = Field(ge=0, description="Approximate whitespace word/token count.")
    chunk_type: Literal["prose", "table"] = Field(
        description="Whether this chunk represents narrative prose or a structured financial table."
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Filing provenance metadata (ticker, doc_type, fiscal_year, section, source_file).",
    )


class CorpusOverviewResponse(BaseModel):
    """Tenant-safe overview of indexed documents, facets, and sample chunks."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "ok",
                "snapshot_id": "finsight_filings_module1_v2:d207f41b63af1996",
                "total_chunks": 11712,
                "tickers": [{"value": "AAPL", "count": 2140}, {"value": "MSFT", "count": 1980}],
                "doc_types": [{"value": "10-K", "count": 8420}, {"value": "10-Q", "count": 3292}],
                "chunk_types": [{"value": "prose", "count": 9850}, {"value": "table", "count": 1862}],
                "sample_chunks": [
                    {
                        "chunk_id": "aapl-10k-2024-c0182",
                        "text_preview": "Products and Services gross margin increased in 2024 driven by Services mix...",
                        "token_estimate": 168,
                        "chunk_type": "prose",
                        "metadata": {"ticker": "AAPL", "doc_type": "10-K", "fiscal_year": 2024},
                    }
                ],
            }
        }
    )

    status: Literal["ok", "empty", "unavailable"]
    snapshot_id: str | None = None
    total_chunks: int = Field(default=0, ge=0)
    tickers: list[CorpusFacetCount] = Field(default_factory=list)
    doc_types: list[CorpusFacetCount] = Field(default_factory=list)
    chunk_types: list[CorpusFacetCount] = Field(default_factory=list)
    sample_chunks: list[CorpusChunkSample] = Field(default_factory=list)


class HealthResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "ok",
                "qdrant": "ok",
                "collection": "finsight_filings_module1_v2",
                "corpus_count": 11712,
                "bm25": "ok",
                "snapshot_id": "d207f41b63af1996",
                "agent_run_store": "postgres",
                "auth_enabled": True,
                "enterprise_store": "postgres",
                "demo_accounts_seeded": True,
                "observability_store": "postgres",
                "job_backend": "redis",
                "rate_limit_backend": "redis",
            }
        }
    )

    status: str
    qdrant: str
    collection: str
    corpus_count: int | None = None
    bm25: str
    snapshot_id: str | None = None
    agent_run_store: str | None = None
    auth_enabled: bool = False
    enterprise_store: str = "disabled"
    demo_accounts_seeded: bool = False
    observability_store: str = "memory"
    job_backend: str = "inline"
    rate_limit_backend: str = "off"
    retrieval_cache: dict[str, Any] | None = None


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
    snapshot_id: str | None = None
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
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "evidence_grades": {"aapl-10k-2024-c0182": 3, "aapl-10k-2024-c0189": 1},
                "complete": True,
                "notes": "Confirmed Consolidated Statements of Operations gross margin table.",
            }
        }
    )

    evidence_grades: dict[str, int] = Field(
        default_factory=dict,
        max_length=500,
        description="Mapping from chunk_id to graded relevance score (0-3).",
    )
    complete: bool = Field(
        default=False,
        description="Marks human review for this benchmark query as finalized.",
    )
    notes: str = Field(
        default="",
        max_length=2000,
        description="Optional reviewer rationale or ambiguity notes.",
    )


class JudgmentResponse(BaseModel):
    id: str
    judgment_status: str
    qrel_count: int
    draft_qrel_count: int
    judgment_updated_at: str


class EvaluationRunRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "modes": ["dense", "sparse", "hybrid", "reranked"],
                "candidate_k": 24,
            }
        }
    )

    modes: list[Literal["dense", "sparse", "hybrid", "reranked"]] = Field(
        default_factory=lambda: ["dense", "sparse", "hybrid", "reranked"],
        min_length=1,
        max_length=4,
        description="Distinct retrieval modes to benchmark across the evaluation dataset.",
    )
    candidate_k: int = Field(
        default=24,
        ge=1,
        le=200,
        description="Candidate pool depth evaluated for each query.",
    )


class EvaluationJobStatus(BaseModel):
    job_id: str | None = None
    status: Literal["idle", "queued", "running", "complete", "failed"]
    started_at: str | None = None
    completed_at: str | None = None
    snapshot_id: str | None = None
    modes: list[str] = Field(default_factory=list)
    progress: dict[str, int] = Field(default_factory=lambda: {"completed": 0, "total": 0})
    error: str | None = None


class RetrievalCacheStatsResponse(BaseModel):
    """Live telemetry counters for the tenant-scoped embedding and search cache."""

    enabled: bool
    backend: Literal["off", "memory", "redis"]
    hits: int = Field(ge=0)
    misses: int = Field(ge=0)
    hit_rate: float = Field(ge=0.0, le=1.0)
    embedding_hits: int = Field(ge=0)
    embedding_misses: int = Field(ge=0)
    search_hits: int = Field(ge=0)
    search_misses: int = Field(ge=0)
    estimated_ms_saved: float = Field(ge=0.0)
    entries: int = Field(ge=0)


class FaithfulnessEvidenceItem(BaseModel):
    chunk_id: str = Field(min_length=1, max_length=200)
    text: str = Field(min_length=1, max_length=20000)


class FaithfulnessRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "answer": "Apple reported FY2024 net sales of $391.0B and gross margin of 46.2% [ID c1].",
                "evidence": [
                    {
                        "chunk_id": "c1",
                        "text": "Consolidated Statements (in millions): Total net sales $ 391,035; Gross margin 46.2%.",
                    }
                ],
            }
        }
    )

    answer: str = Field(
        min_length=1,
        max_length=12000,
        description="Generated answer prose containing inline `[ID chunk_id]` citations.",
    )
    evidence: list[FaithfulnessEvidenceItem] = Field(
        default_factory=list,
        max_length=50,
        description="Retrieved filing evidence chunks against which claims and numbers are audited.",
    )


class ClaimAuditItem(BaseModel):
    sentence: str
    status: Literal["supported", "numeric_mismatch", "invalid_citation", "uncited"]
    cited_ids: list[str]
    unknown_ids: list[str]
    numeric_mentions: list[str]
    mismatched_numbers: list[str]


class FaithfulnessResponse(BaseModel):
    faithfulness_score: float = Field(ge=0.0, le=1.0)
    numeric_accuracy: float = Field(ge=0.0, le=1.0)
    citation_coverage: float = Field(ge=0.0, le=1.0)
    supported_claim_count: int = Field(ge=0)
    unsupported_claim_count: int = Field(ge=0)
    numeric_mismatch_count: int = Field(ge=0)
    total_claim_count: int = Field(ge=0)
    abstention_detected: bool
    valid_citation_count: int = Field(ge=0)
    invalid_citation_count: int = Field(ge=0)
    unknown_ids: list[str]
    hallucinated_numbers: list[str]
    claims: list[ClaimAuditItem]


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
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "query": "Summarize Apple's FY2024 Services revenue growth and gross margin drivers.",
                "provider_id": "ollama",
                "model_id": "gemma4:12b-mlx",
                "mode": "hybrid",
                "filters": {"ticker": "AAPL", "fiscal_year": 2024},
                "top_k": 6,
                "max_output_tokens": 800,
                "deadline_seconds": 120,
            }
        }
    )

    query: str = Field(
        min_length=2,
        max_length=4000,
        description="Research question to answer strictly from retrieved filing evidence.",
    )
    provider_id: str = Field(
        min_length=1,
        max_length=30,
        description="Configured LLM provider identifier (e.g. ollama, openai, anthropic, gemini).",
    )
    model_id: str = Field(
        min_length=1,
        max_length=200,
        description="Target model identifier supported by the selected provider.",
    )
    mode: Literal["dense", "sparse", "hybrid", "reranked"] = Field(
        default="hybrid",
        description="Retrieval strategy used to assemble prompt evidence.",
    )
    filters: dict[str, Any] = Field(
        default_factory=dict,
        description="Optional corpus metadata filter constraints.",
    )
    top_k: int = Field(
        default=6,
        ge=1,
        le=12,
        description="Number of evidence passages supplied in the LLM prompt context.",
    )
    max_output_tokens: int = Field(
        default=800,
        ge=32,
        le=4096,
        description="Upper bound on generated completion tokens.",
    )
    deadline_seconds: float = Field(
        default=120,
        ge=1,
        le=300,
        description="End-to-end streaming synthesis deadline in seconds.",
    )


class AgentCalculation(BaseModel):
    tool: Literal["calculate_growth_rate", "calculate_margin"] = Field(
        description="Deterministic financial calculator tool name."
    )
    start_value: float | None = Field(default=None, description="Starting value for growth rate.")
    end_value: float | None = Field(default=None, description="Ending value for growth rate.")
    numerator: float | None = Field(default=None, description="Margin numerator (e.g. gross profit).")
    denominator: float | None = Field(default=None, description="Margin denominator (e.g. revenue).")


class AgentScope(BaseModel):
    ticker: str = Field(
        min_length=1,
        max_length=10,
        description="Public equity ticker symbol (e.g. AAPL, MSFT).",
    )
    fiscal_year: int | None = Field(
        default=None,
        ge=1900,
        le=2100,
        description="Optional fiscal year scope for comparative queries.",
    )
    label: str = Field(
        default="",
        max_length=80,
        description="Display label for this scope in comparison outputs.",
    )


class AgentRunRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "workflow": "comparison",
                "query": "Compare Apple and Microsoft FY2024 cloud and services revenue momentum.",
                "scopes": [
                    {"ticker": "AAPL", "fiscal_year": 2024, "label": "Apple FY24"},
                    {"ticker": "MSFT", "fiscal_year": 2024, "label": "Microsoft FY24"},
                ],
                "calculations": [
                    {
                        "tool": "calculate_growth_rate",
                        "start_value": 85200.0,
                        "end_value": 96169.0,
                    }
                ],
                "mode": "hybrid",
                "top_k": 5,
                "max_steps": 8,
                "deadline_seconds": 120,
            }
        }
    )

    workflow: Literal["research", "comparison"] = Field(
        description="Agent execution graph: single-thesis `research` or multi-entity `comparison`."
    )
    query: str = Field(
        min_length=1,
        max_length=2000,
        description="Research objective executed by the agent runtime.",
    )
    scopes: list[AgentScope] = Field(
        default_factory=list,
        max_length=4,
        description="Up to 4 ticker/fiscal-year comparison scopes.",
    )
    calculations: list[AgentCalculation] = Field(
        default_factory=list,
        max_length=4,
        description="Optional deterministic financial calculations to run alongside retrieval.",
    )
    provider_id: str | None = Field(
        default=None,
        max_length=30,
        description="Optional LLM provider override; defaults to gateway default.",
    )
    model_id: str | None = Field(
        default=None,
        max_length=200,
        description="Optional model override paired with provider_id.",
    )
    mode: Literal["dense", "sparse", "hybrid", "reranked"] = Field(
        default="hybrid",
        description="Retrieval strategy invoked by evidence steps.",
    )
    top_k: int = Field(
        default=5,
        ge=1,
        le=8,
        description="Top evidence passages retrieved per scope.",
    )
    max_steps: int = Field(
        default=8,
        ge=1,
        le=12,
        description="Safety cap on runtime execution steps.",
    )
    deadline_seconds: int = Field(
        default=120,
        ge=1,
        le=300,
        description="Wall-clock budget for the run in seconds.",
    )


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
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "admin@finsight.local",
                "password": "change-me-in-env",
            }
        }
    )

    email: str = Field(
        min_length=3,
        max_length=254,
        description="Registered enterprise user email address.",
    )
    password: str = Field(
        min_length=1,
        max_length=200,
        description="Account password verified against PBKDF2/bcrypt credential store.",
    )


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
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "ci-research-pipeline",
                "role": "analyst",
                "expires_in_days": 90,
            }
        }
    )

    name: str = Field(
        min_length=1,
        max_length=100,
        description="Human-readable label for tracking the API key in audit logs.",
    )
    role: Literal["viewer", "analyst", "admin"] = Field(
        default="analyst",
        description="RBAC role bound to requests authenticated with this key.",
    )
    expires_in_days: int | None = Field(
        default=None,
        ge=1,
        le=3650,
        description="Optional lifetime in days before automatic expiration.",
    )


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
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Q4 2026 Internal Valuation Memo — AAPL",
                "filename": "aapl-q4-valuation-memo.txt",
                "ticker": "AAPL",
                "doc_type": "PRIVATE_MEMO",
                "content": (
                    "Internal Equity Research Note: Apple Services recurring margin expanded "
                    "by 140 bps YoY in Q4 FY2026 driven by cloud storage and licensing mix."
                ),
            }
        }
    )

    title: str = Field(
        min_length=1,
        max_length=200,
        description="Document display title stored in tenant catalog.",
    )
    filename: str = Field(
        min_length=1,
        max_length=200,
        description="Source filename used for citation attribution.",
    )
    content: str = Field(
        min_length=10,
        max_length=250_000,
        description="Plain-text body indexed into the tenant-isolated Qdrant & BM25 namespaces.",
    )
    ticker: str | None = Field(
        default=None,
        max_length=16,
        description="Optional equity ticker tag for filtered retrieval.",
    )
    doc_type: str = Field(
        default="PRIVATE_FILING",
        min_length=1,
        max_length=40,
        description="Document classification label (e.g. PRIVATE_FILING, PRIVATE_MEMO).",
    )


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
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "daily_retrieval_limit": 2500,
                "daily_chat_limit": 500,
                "daily_agent_run_limit": 200,
                "agent_run_retention_days": 90,
            }
        }
    )

    daily_retrieval_limit: int | None = Field(
        default=None,
        ge=1,
        le=1_000_000,
        description="Maximum retrieval queries allowed per UTC day.",
    )
    daily_chat_limit: int | None = Field(
        default=None,
        ge=1,
        le=1_000_000,
        description="Maximum gateway research streams allowed per UTC day.",
    )
    daily_agent_run_limit: int | None = Field(
        default=None,
        ge=1,
        le=1_000_000,
        description="Maximum agent runs permitted per UTC day.",
    )
    agent_run_retention_days: int | None = Field(
        default=None,
        ge=1,
        le=3650,
        description="Retention window in days for stored agent run transcripts.",
    )


class PurgeRunsRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"example": {"older_than_days": 30}}
    )

    older_than_days: int | None = Field(
        default=None,
        ge=0,
        le=3650,
        description="Delete runs older than N days; defaults to org agent_run_retention_days.",
    )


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
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "max_p95_latency_ms": 2500.0,
                "max_error_rate_pct": 5.0,
                "max_fallback_rate_pct": 15.0,
                "min_citation_coverage_pct": 85.0,
                "max_daily_cost_usd": 50.0,
                "retention_days": 30,
            }
        }
    )

    max_p95_latency_ms: float | None = Field(
        default=None,
        gt=0,
        le=600_000,
        description="Alert trigger when window P95 latency (ms) exceeds this threshold.",
    )
    max_error_rate_pct: float | None = Field(
        default=None,
        ge=0,
        le=100,
        description="Alert trigger when error percentage exceeds this threshold.",
    )
    max_fallback_rate_pct: float | None = Field(
        default=None,
        ge=0,
        le=100,
        description="Alert trigger when LLM provider fallback percentage exceeds threshold.",
    )
    min_citation_coverage_pct: float | None = Field(
        default=None,
        ge=0,
        le=100,
        description="Alert trigger when verified citation coverage drops below percentage.",
    )
    max_daily_cost_usd: float | None = Field(
        default=None,
        ge=0,
        le=100_000,
        description="Alert trigger when cumulative window USD spend exceeds ceiling.",
    )
    retention_days: int | None = Field(
        default=None,
        ge=1,
        le=3650,
        description="Telemetry retention window in days.",
    )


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
    model_config = ConfigDict(
        json_schema_extra={"example": {"older_than_days": 30}}
    )

    older_than_days: int | None = Field(
        default=None,
        ge=0,
        le=3650,
        description="Delete traces/spans older than N days; defaults to org retention_days.",
    )


class PurgeTelemetryResponse(BaseModel):
    purged_count: int
    cutoff: str
