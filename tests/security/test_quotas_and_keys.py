"""Daily quota enforcement, API key lifecycle, and tenant-scoped run retention purge tests."""

from __future__ import annotations

import time

from finsight.enterprise.models import Principal
from finsight.enterprise.security import generate_api_key
from finsight.runtime.engine import RunRequest


def test_daily_quotas_and_idempotent_run_non_double_count(enterprise_harness, monkeypatch):
    client = enterprise_harness.client
    admin_headers = enterprise_harness.auth_headers("a_admin")
    analyst_headers = enterprise_harness.auth_headers("a_analyst")

    # Tight limits for Org A: 2 retrieval calls, 1 chat, 1 agent_run.
    updated = client.put(
        "/api/v1/admin/quotas",
        headers=admin_headers,
        json={
            "daily_retrieval_limit": 2,
            "daily_chat_limit": 1,
            "daily_agent_run_limit": 1,
            "agent_run_retention_days": 30,
        },
    )
    assert updated.status_code == 200

    assert (
        client.post(
            "/api/v1/retrieval/search", headers=analyst_headers, json={"query": "Apple"}
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/retrieval/search", headers=analyst_headers, json={"query": "Microsoft"}
        ).status_code
        == 200
    )
    over_ret = client.post(
        "/api/v1/retrieval/search", headers=analyst_headers, json={"query": "Apple"}
    )
    assert over_ret.status_code == 429
    assert over_ret.json()["metric"] == "retrieval"

    # Org B quota stays unaffected.
    assert (
        client.post(
            "/api/v1/retrieval/search",
            headers=enterprise_harness.auth_headers("b_admin"),
            json={"query": "Apple"},
        ).status_code
        == 200
    )

    # Chat quota: 1st opens stream (no evidence fallback without Ollama), 2nd returns 429.
    monkeypatch.setattr("finsight.api._agent_executor", None, raising=False)
    chat_1 = client.post(
        "/api/v1/gateway/chat/stream",
        headers=analyst_headers,
        json={
            "query": "nonexistenttermxyz",
            "provider_id": "ollama",
            "model_id": "qwen:latest",
        },
    )
    assert chat_1.status_code == 200
    chat_2 = client.post(
        "/api/v1/gateway/chat/stream",
        headers=analyst_headers,
        json={"query": "Apple revenue", "provider_id": "ollama", "model_id": "qwen:latest"},
    )
    assert chat_2.status_code == 429

    # Agent run quota: idempotent retry must NOT consume a second quota unit!
    class _ImmediateNoopExecutor:
        def submit(self, _fn):
            return None

    from finsight.api import services

    monkeypatch.setattr(services, "_agent_executor", _ImmediateNoopExecutor())
    run_payload = {"workflow": "research", "query": "Summarize Apple revenue"}
    r1 = client.post(
        "/api/v1/agents/runs",
        headers={**analyst_headers, "Idempotency-Key": "idem-q-1"},
        json=run_payload,
    )
    assert r1.status_code == 202
    r1_retry = client.post(
        "/api/v1/agents/runs",
        headers={**analyst_headers, "Idempotency-Key": "idem-q-1"},
        json=run_payload,
    )
    assert r1_retry.status_code == 202
    assert r1_retry.json()["run_id"] == r1.json()["run_id"]

    r2 = client.post(
        "/api/v1/agents/runs",
        headers={**analyst_headers, "Idempotency-Key": "idem-q-2"},
        json=run_payload,
    )
    assert r2.status_code == 429
    assert r2.json()["metric"] == "agent_run"


def test_api_key_lifecycle_rotate_revoke_expiry_and_retention_purge(enterprise_harness):
    client = enterprise_harness.client
    admin_headers = enterprise_harness.auth_headers("a_admin")

    created = client.post(
        "/api/v1/admin/keys",
        headers=admin_headers,
        json={"name": "automation-bot", "role": "analyst", "expires_in_days": 30},
    )
    assert created.status_code == 201
    key_id = created.json()["key"]["key_id"]
    raw_key = created.json()["raw_key"]
    assert raw_key.startswith("fs_live_")

    # X-API-Key authenticates and respects key role (analyst can search, cannot read admin keys).
    assert (
        client.post(
            "/api/v1/retrieval/search",
            headers={"X-API-Key": raw_key},
            json={"query": "Apple"},
        ).status_code
        == 200
    )
    assert client.get("/api/v1/admin/keys", headers={"X-API-Key": raw_key}).status_code == 403

    # Rotate issues replacement raw key and invalidates old key atomically.
    rotated = client.post(f"/api/v1/admin/keys/{key_id}/rotate", headers=admin_headers)
    assert rotated.status_code == 200
    new_key_id = rotated.json()["key"]["key_id"]
    new_raw_key = rotated.json()["raw_key"]
    assert (
        client.post(
            "/api/v1/retrieval/search",
            headers={"X-API-Key": raw_key},
            json={"query": "Apple"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/retrieval/search",
            headers={"X-API-Key": new_raw_key},
            json={"query": "Apple"},
        ).status_code
        == 200
    )

    # Revoke disables new key immediately.
    assert (
        client.post(f"/api/v1/admin/keys/{new_key_id}/revoke", headers=admin_headers).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/retrieval/search",
            headers={"X-API-Key": new_raw_key},
            json={"query": "Apple"},
        ).status_code
        == 401
    )

    # Expired key rejected.
    exp_raw, exp_prefix, exp_hash = generate_api_key()
    enterprise_harness.repo.create_api_key(
        org_id=enterprise_harness.org_a_id,
        created_by_user_id=None,
        name="expired",
        key_prefix=exp_prefix,
        key_hash=exp_hash,
        role="viewer",
        expires_at=time.time() - 60,
    )
    assert (
        client.get("/api/v1/auth/me", headers={"X-API-Key": exp_raw}).status_code == 401
    )

    # Tenant-scoped retention purge deletes only old terminal runs for caller's org.
    old_a, _ = enterprise_harness.run_store.create(
        RunRequest(workflow="research", query="old a"),
        "old-a",
        org_id=enterprise_harness.org_a_id,
    )
    old_a.status = "completed"
    old_a.updated_at = time.time() - (45 * 86_400)

    old_b, _ = enterprise_harness.run_store.create(
        RunRequest(workflow="research", query="old b"),
        "old-b",
        org_id=enterprise_harness.org_b_id,
    )
    old_b.status = "completed"
    old_b.updated_at = time.time() - (45 * 86_400)

    purge = client.post(
        "/api/v1/admin/runs/purge",
        headers=admin_headers,
        json={"older_than_days": 30},
    )
    assert purge.status_code == 200
    assert purge.json()["purged_count"] == 1
    assert enterprise_harness.run_store.get(old_a.run_id) is None
    assert enterprise_harness.run_store.get(old_b.run_id) is not None
    assert isinstance(Principal(org_id="x", org_slug="x", org_name="X", role="admin", auth_type="jwt"), Principal)
