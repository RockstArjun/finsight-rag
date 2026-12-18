"""Redaction and privacy-preserving query fingerprinting for telemetry."""

from __future__ import annotations

import hashlib
from typing import Any

_FORBIDDEN_KEYS = frozenset(
    {
        "password",
        "password_hash",
        "raw_key",
        "key_hash",
        "api_key",
        "x_api_key",
        "token",
        "access_token",
        "authorization",
        "secret",
        "jwt_secret",
        "dsn",
        "database_url",
        "prompt",
        "prompts",
        "messages",
        "query",
        "content",
        "text",
        "answer",
    }
)


def query_fingerprint(query: str) -> dict[str, Any]:
    """Return a non-reversible fingerprint so traces group repeats without storing prompts."""
    text = str(query or "")
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
    return {"query_sha256_prefix": digest, "query_chars": len(text)}


def sanitize_telemetry_attributes(attributes: dict[str, Any] | None) -> dict[str, Any]:
    """Drop secrets, credentials, DSNs, raw prompts, and raw filing content."""
    if not attributes:
        return {}
    return _sanitize_mapping(attributes)


def _sanitize_mapping(mapping: dict[str, Any]) -> dict[str, Any]:
    cleaned: dict[str, Any] = {}
    for key, value in mapping.items():
        lowered = str(key).lower().strip()
        if lowered in _FORBIDDEN_KEYS or any(
            frag in lowered
            for frag in ("password", "secret", "token", "key_hash", "raw_key", "dsn", "prompt")
        ):
            continue
        cleaned[str(key)] = _sanitize_value(value)
    return cleaned


def _sanitize_value(value: Any) -> Any:
    if isinstance(value, dict):
        return _sanitize_mapping(value)
    if isinstance(value, (list, tuple)):
        return [_sanitize_value(item) for item in value[:25]]
    if isinstance(value, str):
        return value[:256]
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    return str(value)[:256]
