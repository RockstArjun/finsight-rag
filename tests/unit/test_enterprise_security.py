"""Unit tests for enterprise security primitives and private document chunking."""

from __future__ import annotations

import time

import pytest

from finsight.enterprise.chunking import chunk_private_document
from finsight.enterprise.models import AuthenticationError, Principal
from finsight.enterprise.security import (
    ROLE_PERMISSIONS,
    extract_key_prefix,
    generate_api_key,
    has_permission,
    hash_api_key,
    hash_password,
    issue_jwt,
    sanitize_audit_metadata,
    verify_jwt,
    verify_password,
)

_JWT_SECRET = "unit-test-jwt-secret-with-at-least-32-chars"
_OTHER_SECRET = "different-jwt-secret-with-at-least-32-chars"


def test_password_hashing_and_verification():
    digest = hash_password("correct-horse-battery-staple")
    assert digest.startswith("pbkdf2_sha256$")
    assert verify_password("correct-horse-battery-staple", digest) is True
    assert verify_password("wrong-password", digest) is False
    assert verify_password("anything", "malformed-hash") is False
    assert verify_password("", digest) is False

    with pytest.raises(ValueError, match="8 characters"):
        hash_password("short")


def test_api_key_generation_hash_and_prefix():
    raw_key, prefix, key_hash = generate_api_key()
    assert raw_key.startswith("fs_live_")
    assert extract_key_prefix(raw_key) == prefix
    assert extract_key_prefix("bad_token") is None
    assert extract_key_prefix("fs_live_bad_secret") is None
    assert hash_api_key(raw_key) == key_hash
    assert raw_key not in key_hash


def test_jwt_issue_verify_tamper_and_expiry():
    principal = Principal(
        org_id="org-1",
        org_slug="acme",
        org_name="Acme Capital",
        role="analyst",
        auth_type="jwt",
        user_id="user-1",
        email="analyst@acme.com",
    )
    with pytest.raises(ValueError, match="32 characters"):
        issue_jwt(principal, "too-short")

    token = issue_jwt(principal, _JWT_SECRET, ttl_seconds=60)
    payload = verify_jwt(token, _JWT_SECRET)
    assert payload["sub"] == "user-1"
    assert payload["org_id"] == "org-1"
    assert payload["role"] == "analyst"

    with pytest.raises(AuthenticationError):
        verify_jwt(token + "tamper", _JWT_SECRET)

    with pytest.raises(AuthenticationError):
        verify_jwt(token, _OTHER_SECRET)

    with pytest.raises(AuthenticationError):
        verify_jwt("not-a-jwt", _JWT_SECRET)

    expired = issue_jwt(principal, _JWT_SECRET, ttl_seconds=-5)
    with pytest.raises(AuthenticationError, match="expired"):
        verify_jwt(expired, _JWT_SECRET)


def test_rbac_role_permissions_monotonic():
    assert ROLE_PERMISSIONS["viewer"] < ROLE_PERMISSIONS["analyst"]
    assert ROLE_PERMISSIONS["analyst"] < ROLE_PERMISSIONS["admin"]
    assert has_permission("viewer", "retrieval:read") is True
    assert has_permission("viewer", "gateway:chat") is False
    assert has_permission("analyst", "documents:write") is True
    assert has_permission("analyst", "admin:keys") is False
    assert has_permission("admin", "admin:keys") is True
    assert has_permission("unknown", "retrieval:read") is False


def test_sanitize_audit_metadata_strips_secrets_and_raw_text():
    raw = {
        "action_note": "ok",
        "password": "secret-password",
        "api_key": "fs_live_123_abc",
        "raw_key": "fs_live_123_abc",
        "prompt": "sensitive prompt",
        "content": "full raw filing body",
        "nested": {"access_token": "jwt-value", "safe_count": 3},
        "items": [{"key_hash": "hashval", "role": "admin"}],
        "long_note": "x" * 300,
    }
    cleaned = sanitize_audit_metadata(raw)
    assert cleaned["action_note"] == "ok"
    assert "password" not in cleaned
    assert "api_key" not in cleaned
    assert "raw_key" not in cleaned
    assert "prompt" not in cleaned
    assert "content" not in cleaned
    assert cleaned["nested"] == {"safe_count": 3}
    assert cleaned["items"] == [{"role": "admin"}]
    assert len(cleaned["long_note"]) == 256
    assert sanitize_audit_metadata(None) == {}


def test_chunk_private_document_tags_tenant_and_validates_input():
    long_text = "\n\n".join([f"Paragraph {i}: revenue grew steadily across segments." for i in range(60)])
    chunks = chunk_private_document(
        org_id="org-a",
        document_id="doc-1",
        title="Internal Memo",
        filename="memo.txt",
        content=long_text,
        ticker="acme",
        max_chars=500,
        overlap_chars=50,
    )
    assert len(chunks) > 1
    for idx, chunk in enumerate(chunks):
        meta = chunk["metadata"]
        assert meta["visibility"] == "private"
        assert meta["tenant_id"] == "org-a"
        assert meta["document_id"] == "doc-1"
        assert meta["ticker"] == "ACME"
        assert meta["chunk_index"] == idx
        assert chunk["token_count"] >= 1

    with pytest.raises(ValueError, match="empty"):
        chunk_private_document(
            org_id="org-a",
            document_id="doc-2",
            title="Empty",
            filename="empty.txt",
            content="   \n  ",
        )
    assert time.time() > 0
