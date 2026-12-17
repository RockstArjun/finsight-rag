"""RBAC permission matrix and fail-closed startup/unauthenticated checks."""

from __future__ import annotations

from fastapi.testclient import TestClient

from finsight.api import auth
from finsight.api.main import app


def test_unauthenticated_requests_rejected_and_health_stays_public(enterprise_harness):
    client = enterprise_harness.client
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/health").json()["auth_enabled"] is True

    assert client.get("/api/v1/auth/me").status_code == 401
    assert (
        client.post("/api/v1/retrieval/search", json={"query": "revenue"}).status_code == 401
    )
    assert (
        client.post(
            "/api/v1/agents/runs",
            headers={"Idempotency-Key": "unauth-1"},
            json={"workflow": "research", "query": "revenue"},
        ).status_code
        == 401
    )
    assert client.get("/api/v1/admin/keys").status_code == 401


def test_role_matrix_viewer_analyst_admin(enterprise_harness):
    client = enterprise_harness.client
    viewer_headers = enterprise_harness.auth_headers("a_viewer")
    analyst_headers = enterprise_harness.auth_headers("a_analyst")
    admin_headers = enterprise_harness.auth_headers("a_admin")

    # Viewer can read retrieval, eval queries, providers, documents list; cannot write/chat/admin.
    assert (
        client.post("/api/v1/retrieval/search", headers=viewer_headers, json={"query": "Apple"}).status_code
        == 200
    )
    assert client.get("/api/v1/admin/documents", headers=viewer_headers).status_code == 200
    assert client.get("/api/v1/gateway/providers", headers=viewer_headers).status_code == 200
    assert (
        client.post(
            "/api/v1/gateway/chat/stream",
            headers=viewer_headers,
            json={
                "query": "Apple revenue?",
                "provider_id": "ollama",
                "model_id": "qwen:latest",
            },
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/agents/runs",
            headers={**viewer_headers, "Idempotency-Key": "viewer-run"},
            json={"workflow": "research", "query": "Apple"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/admin/documents",
            headers=viewer_headers,
            json={
                "title": "Blocked",
                "filename": "b.txt",
                "content": "Viewer cannot upload private documents.",
            },
        ).status_code
        == 403
    )
    assert client.get("/api/v1/admin/keys", headers=viewer_headers).status_code == 403
    assert client.get("/api/v1/admin/quotas", headers=viewer_headers).status_code == 403
    assert client.get("/api/v1/admin/audit", headers=viewer_headers).status_code == 403

    # Analyst can upload private documents and start evaluation/agent runs, cannot delete or manage keys/quotas/audit.
    uploaded = client.post(
        "/api/v1/admin/documents",
        headers=analyst_headers,
        json={
            "title": "Analyst Note",
            "filename": "analyst.txt",
            "content": "Analyst internal filing excerpt for Acme Capital.",
        },
    )
    assert uploaded.status_code == 201
    doc_id = uploaded.json()["document_id"]
    assert client.delete(f"/api/v1/admin/documents/{doc_id}", headers=analyst_headers).status_code == 403
    assert client.get("/api/v1/admin/keys", headers=analyst_headers).status_code == 403
    assert client.get("/api/v1/admin/quotas", headers=analyst_headers).status_code == 403
    assert client.post("/api/v1/admin/runs/purge", headers=analyst_headers, json={}).status_code == 403
    assert client.get("/api/v1/admin/audit", headers=analyst_headers).status_code == 403

    # Admin succeeds across admin endpoints and cleanup.
    assert client.get("/api/v1/admin/keys", headers=admin_headers).status_code == 200
    assert client.get("/api/v1/admin/quotas", headers=admin_headers).status_code == 200
    assert client.get("/api/v1/admin/audit", headers=admin_headers).status_code == 200
    assert client.delete(f"/api/v1/admin/documents/{doc_id}", headers=admin_headers).status_code == 200


def test_fail_closed_503_when_auth_enabled_without_enterprise_store(monkeypatch):
    monkeypatch.setenv("AUTH_ENABLED", "true")
    monkeypatch.setenv("AUTH_JWT_SECRET", "configured-secret")
    monkeypatch.setenv("ENTERPRISE_DATABASE_URL", "")
    monkeypatch.setenv("AGENT_RUN_DATABASE_URL", "")
    auth.reset_enterprise_service()

    with TestClient(app) as client:
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "admin@acme.com", "password": "pw"},
        )
        assert resp.status_code == 503
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        assert health.json()["auth_enabled"] is True
        assert health.json()["enterprise_store"].startswith("unavailable")
