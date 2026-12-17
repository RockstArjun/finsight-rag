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


class HealthResponse(BaseModel):
    status: str
    qdrant: str
    collection: str
    corpus_count: int | None = None
    bm25: str
    snapshot_id: str | None = None
    agent_run_store: str | None = None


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
    trace: list[dict[str, Any]] = Field(default_factory=list)
    evidence: list[dict[str, Any]] = Field(default_factory=list)
    calculations: list[dict[str, Any]] = Field(default_factory=list)
    answer: str = ""
    error: str | None = None
    created_at: float
    updated_at: float
