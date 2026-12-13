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
