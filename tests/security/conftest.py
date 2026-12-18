"""Shared fixtures for Module 4 security, isolation, RBAC, quota, and audit suites."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest
from fastapi.testclient import TestClient

from finsight.api import auth, observability, services
from finsight.api.main import app
from finsight.enterprise.repository import InMemoryEnterpriseRepository
from finsight.enterprise.security import hash_password
from finsight.enterprise.service import EnterpriseService
from finsight.indexing.bm25_index import BM25Index
from finsight.observability import InMemoryTelemetryRepository, ObservabilityService
from finsight.retrieval.filters import metadata_matches, strip_reserved_filters, visibility_matches
from finsight.retrieval.hybrid_retriever import HybridRetriever
from finsight.runtime.engine import AgentRunStore


class InMemoryTenantVectorStore:
    """In-memory vector store honoring tenant_id/visibility filtering like Qdrant."""

    def __init__(self, initial_chunks: list[dict[str, Any]]) -> None:
        self.chunks: list[dict[str, Any]] = [dict(item) for item in initial_chunks]

    def count(self) -> int:
        return len(self.chunks)

    def upsert_private_chunks(self, chunks: list[dict[str, Any]]) -> int:
        self.chunks.extend(dict(item) for item in chunks)
        return len(chunks)

    def delete_by_document_id(self, org_id: str, document_id: str) -> int:
        kept = []
        removed = 0
        for item in self.chunks:
            meta = item.get("metadata") or {}
            if str(meta.get("tenant_id") or "") == str(org_id) and str(
                meta.get("document_id") or ""
            ) == str(document_id):
                removed += 1
            else:
                kept.append(item)
        self.chunks = kept
        return removed

    def similarity_search(
        self,
        query: str,
        k: int,
        filters: dict | None = None,
        *,
        tenant_id: str | None = None,
    ) -> list[dict]:
        clean = strip_reserved_filters(filters)
        tokens = set(query.lower().split())
        scored: list[tuple[float, dict[str, Any]]] = []
        for item in self.chunks:
            meta = item.get("metadata") or {}
            if not metadata_matches(meta, clean):
                continue
            if not visibility_matches(meta, tenant_id):
                continue
            overlap = sum(1 for tok in tokens if tok in item["text"].lower())
            scored.append((float(overlap or 0.1), item))
        scored.sort(key=lambda pair: (-pair[0], str(pair[1]["chunk_id"])))
        return [
            {
                "chunk_id": str(item["chunk_id"]),
                "text": item["text"],
                "score": score,
                "metadata": dict(item.get("metadata") or {}),
            }
            for score, item in scored[:k]
        ]

    def expand_parent_context(
        self,
        results: list[dict],
        window: int = 1,
        *,
        tenant_id: str | None = None,
    ) -> list[dict]:
        expanded = []
        for result in results:
            item = dict(result)
            parent_id = (item.get("metadata") or {}).get("parent_id")
            idx = (item.get("metadata") or {}).get("chunk_index")
            if not parent_id or idx is None:
                item["context_chunks"] = []
            else:
                siblings = [
                    chunk
                    for chunk in self.chunks
                    if (chunk.get("metadata") or {}).get("parent_id") == parent_id
                    and visibility_matches(chunk.get("metadata") or {}, tenant_id)
                    and str(chunk["chunk_id"]) != str(item["chunk_id"])
                    and abs(int((chunk.get("metadata") or {}).get("chunk_index", -99)) - int(idx))
                    <= window
                ]
                item["context_chunks"] = siblings
            expanded.append(item)
        return expanded


@dataclass
class EnterpriseHarness:
    client: TestClient
    repo: InMemoryEnterpriseRepository
    enterprise: EnterpriseService
    run_store: AgentRunStore
    org_a_id: str
    org_b_id: str
    tokens: dict[str, str]

    def auth_headers(self, key: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.tokens[key]}"}


@pytest.fixture
def enterprise_harness(monkeypatch) -> EnterpriseHarness:
    monkeypatch.setenv("AGENT_RUN_DATABASE_URL", "")
    monkeypatch.setenv("ENTERPRISE_DATABASE_URL", "")
    monkeypatch.setenv("OBSERVABILITY_DATABASE_URL", "")
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "")
    monkeypatch.setenv("SECRETS_MANAGER_SECRET_ID", "")
    monkeypatch.setenv("JOB_BACKEND", "inline")
    monkeypatch.setenv("RATE_LIMIT_BACKEND", "off")
    monkeypatch.setenv("AUTH_ENABLED", "true")
    jwt_secret = "security-suite-test-secret-key-32bytes-minimum!"
    monkeypatch.setenv("AUTH_JWT_SECRET", jwt_secret)
    from finsight.api.rate_limit import reset_rate_limiter
    from finsight.jobs.queue import reset_job_backend

    auth.reset_enterprise_service()
    observability.reset_observability_service()
    reset_job_backend()
    reset_rate_limiter()

    repo = InMemoryEnterpriseRepository()
    enterprise = EnterpriseService(repo, jwt_secret, jwt_ttl_seconds=3600)
    monkeypatch.setattr(auth, "get_enterprise_service", lambda: enterprise)
    monkeypatch.setattr(services, "get_enterprise_service", lambda: enterprise)

    obs_service = ObservabilityService(InMemoryTelemetryRepository())
    monkeypatch.setattr(observability, "get_observability_service", lambda: obs_service)
    monkeypatch.setattr(services, "get_observability_service", lambda: obs_service)

    run_store = AgentRunStore()
    monkeypatch.setattr(services, "_get_agent_store", lambda: run_store)

    public_chunks = [
        {
            "chunk_id": "pub-aapl-1",
            "text": "Apple public SEC filing reported FY2025 revenue growth across services.",
            "metadata": {
                "ticker": "AAPL",
                "doc_type": "10-K",
                "fiscal_year": 2025,
                "source_file": "aapl_10k.htm",
                "section": "Item 7. MD&A",
                "parent_id": "pub-parent",
                "chunk_index": 0,
            },
        },
        {
            "chunk_id": "pub-msft-1",
            "text": "Microsoft public SEC filing reported Azure cloud revenue expansion.",
            "metadata": {
                "ticker": "MSFT",
                "doc_type": "10-K",
                "fiscal_year": 2025,
                "source_file": "msft_10k.htm",
                "section": "Item 7. MD&A",
                "parent_id": "pub-parent-2",
                "chunk_index": 0,
            },
        },
    ]
    vector_store = InMemoryTenantVectorStore(public_chunks)
    bm25_index = BM25Index()
    bm25_index.build(public_chunks, collection_name="test_enterprise")
    retriever = HybridRetriever(vector_store, bm25_index, top_k=10)
    monkeypatch.setattr(services, "get_stack", lambda: (retriever, bm25_index, "test_enterprise"))

    org_a = repo.create_organization(
        slug="acme",
        name="Acme Capital",
        daily_retrieval_limit=500,
        daily_chat_limit=100,
        daily_agent_run_limit=50,
    )
    org_b = repo.create_organization(
        slug="beta",
        name="Beta Partners",
        daily_retrieval_limit=500,
        daily_chat_limit=100,
        daily_agent_run_limit=50,
    )

    tokens: dict[str, str] = {}
    for label, org, role in (
        ("a_admin", org_a, "admin"),
        ("a_analyst", org_a, "analyst"),
        ("a_viewer", org_a, "viewer"),
        ("b_admin", org_b, "admin"),
        ("b_analyst", org_b, "analyst"),
    ):
        email = f"{label}@example.com"
        password = f"pw-{label}-secret"
        repo.create_user(
            org_id=org.org_id,
            email=email,
            password_hash=hash_password(password),
            role=role,  # type: ignore[arg-type]
        )
        tokens[label] = enterprise.login(email, password)["access_token"]

    with TestClient(app) as client:
        yield EnterpriseHarness(
            client=client,
            repo=repo,
            enterprise=enterprise,
            run_store=run_store,
            org_a_id=org_a.org_id,
            org_b_id=org_b.org_id,
            tokens=tokens,
        )

    auth.reset_enterprise_service()
