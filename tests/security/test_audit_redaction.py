"""Audit completeness and secret/content redaction tests."""

from __future__ import annotations

import json


def test_audit_records_sensitive_actions_and_never_leaks_secrets_or_content(enterprise_harness):
    client = enterprise_harness.client
    admin_headers = enterprise_harness.auth_headers("a_admin")
    analyst_headers = enterprise_harness.auth_headers("a_analyst")
    viewer_headers = enterprise_harness.auth_headers("a_viewer")

    secret_pw = "pw-a_admin-secret"
    secret_doc_body = "ULTRA_CONFIDENTIAL_MERGER_TEXT_DO_NOT_LOG_98765"

    # Trigger auth.login, authz.denied, api_key.create, document.upload, document.delete, quota.update.
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "a_admin@example.com", "password": secret_pw},
    )
    assert login_resp.status_code == 200

    assert client.get("/api/v1/admin/keys", headers=viewer_headers).status_code == 403

    key_resp = client.post(
        "/api/v1/admin/keys",
        headers=admin_headers,
        json={"name": "audit-key", "role": "analyst"},
    )
    assert key_resp.status_code == 201
    raw_key = key_resp.json()["raw_key"]

    doc_resp = client.post(
        "/api/v1/admin/documents",
        headers=analyst_headers,
        json={
            "title": "Confidential Deal",
            "filename": "deal.txt",
            "ticker": "ACME",
            "content": secret_doc_body,
        },
    )
    assert doc_resp.status_code == 201
    doc_id = doc_resp.json()["document_id"]
    assert client.delete(f"/api/v1/admin/documents/{doc_id}", headers=admin_headers).status_code == 200

    assert (
        client.put(
            "/api/v1/admin/quotas",
            headers=admin_headers,
            json={"daily_retrieval_limit": 250},
        ).status_code
        == 200
    )

    audit_resp = client.get("/api/v1/admin/audit?limit=50", headers=admin_headers)
    assert audit_resp.status_code == 200
    events = audit_resp.json()
    actions = {ev["action"] for ev in events}
    assert {
        "auth.login",
        "authz.denied",
        "api_key.create",
        "document.upload",
        "document.delete",
        "quota.update",
    } <= actions

    serialized = json.dumps(events)
    assert secret_pw not in serialized
    assert raw_key not in serialized
    assert secret_doc_body not in serialized
    assert login_resp.json()["access_token"] not in serialized
