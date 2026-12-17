"""Cross-tenant isolation tests for retrieval, context expansion, agent runs, keys, and docs."""

from __future__ import annotations

from finsight.api import services
from finsight.runtime.engine import RunRequest


def test_private_document_visible_to_owner_and_invisible_to_other_org(enterprise_harness):
    client = enterprise_harness.client
    upload = client.post(
        "/api/v1/admin/documents",
        headers=enterprise_harness.auth_headers("a_analyst"),
        json={
            "title": "Project Falcon Deal Memo",
            "filename": "falcon_memo.txt",
            "ticker": "ACME",
            "content": (
                "Project Falcon confidential EBITDA target is $915M in FY2026.\n\n"
                "Proprietary diligence note: Falcon merger synergy runway exceeds $120M."
            ),
        },
    )
    assert upload.status_code == 201
    doc_id = upload.json()["document_id"]

    # Org A sees its own private document + shared public SEC corpus across all retrieval modes.
    for mode in ("dense", "sparse", "hybrid"):
        search_a = client.post(
            "/api/v1/retrieval/search",
            headers=enterprise_harness.auth_headers("a_viewer"),
            json={"query": "Project Falcon EBITDA target", "mode": mode, "expand_context": True},
        )
        assert search_a.status_code == 200
        ids_a = [item["chunk_id"] for item in search_a.json()["results"]]
        texts_a = " ".join(item["text"] for item in search_a.json()["results"])
        assert len(ids_a) >= 1
        assert "Falcon" in texts_a

    # Org B NEVER sees Org A's private chunks, even if attempting to spoof tenant_id/visibility filters.
    for mode in ("dense", "sparse", "hybrid"):
        search_b = client.post(
            "/api/v1/retrieval/search",
            headers=enterprise_harness.auth_headers("b_admin"),
            json={
                "query": "Project Falcon EBITDA target",
                "mode": mode,
                "expand_context": True,
                "filters": {
                    "tenant_id": enterprise_harness.org_a_id,
                    "visibility": "private",
                    "document_id": doc_id,
                    "org_id": enterprise_harness.org_a_id,
                },
            },
        )
        assert search_b.status_code == 200
        payload_b = search_b.json()
        assert "tenant_id" not in payload_b["filters"]
        combined_b = " ".join(item["text"] for item in payload_b["results"])
        assert "Falcon" not in combined_b

    # Both orgs can still read the shared public SEC corpus.
    pub_b = client.post(
        "/api/v1/retrieval/search",
        headers=enterprise_harness.auth_headers("b_admin"),
        json={"query": "Apple revenue services", "mode": "hybrid"},
    )
    assert pub_b.status_code == 200
    assert any(item["chunk_id"] == "pub-aapl-1" for item in pub_b.json()["results"])

    # Cross-tenant document deletion and key operations return 404 (non-enumeration).
    cross_delete = client.delete(
        f"/api/v1/admin/documents/{doc_id}",
        headers=enterprise_harness.auth_headers("b_admin"),
    )
    assert cross_delete.status_code == 404

    docs_b = client.get(
        "/api/v1/admin/documents",
        headers=enterprise_harness.auth_headers("b_admin"),
    )
    assert docs_b.status_code == 200
    assert docs_b.json() == []


def test_agent_runs_and_api_keys_are_strictly_tenant_isolated(enterprise_harness):
    client = enterprise_harness.client
    # Create a run owned by Org A directly via run_store to avoid background thread delays.
    run_a, created = enterprise_harness.run_store.create(
        RunRequest(workflow="research", query="Acme revenue"),
        "shared-idem-key",
        org_id=enterprise_harness.org_a_id,
        user_id="user-a",
    )
    assert created is True

    assert (
        client.get(
            f"/api/v1/agents/runs/{run_a.run_id}",
            headers=enterprise_harness.auth_headers("a_viewer"),
        ).status_code
        == 200
    )
    assert (
        client.get(
            f"/api/v1/agents/runs/{run_a.run_id}",
            headers=enterprise_harness.auth_headers("b_admin"),
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/agents/runs/{run_a.run_id}/cancel",
            headers=enterprise_harness.auth_headers("b_admin"),
        ).status_code
        == 404
    )

    # Idempotency keys are scoped per org: Org B can reuse "shared-idem-key" independently.
    run_b, created_b = enterprise_harness.run_store.create(
        RunRequest(workflow="research", query="Beta revenue"),
        "shared-idem-key",
        org_id=enterprise_harness.org_b_id,
        user_id="user-b",
    )
    assert created_b is True
    assert run_b.run_id != run_a.run_id

    # Cross-tenant API key rotate/revoke returns 404.
    key_a = client.post(
        "/api/v1/admin/keys",
        headers=enterprise_harness.auth_headers("a_admin"),
        json={"name": "acme-key", "role": "analyst"},
    )
    assert key_a.status_code == 201
    key_a_id = key_a.json()["key"]["key_id"]
    assert (
        client.post(
            f"/api/v1/admin/keys/{key_a_id}/revoke",
            headers=enterprise_harness.auth_headers("b_admin"),
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/admin/keys/{key_a_id}/rotate",
            headers=enterprise_harness.auth_headers("b_admin"),
        ).status_code
        == 404
    )
    assert services.get_agent_run(run_a.run_id) is not None
