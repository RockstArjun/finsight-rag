"""Cryptographic helpers, RBAC permission matrix, and audit metadata sanitization."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
import uuid
from typing import Any

from finsight.enterprise.models import AuthenticationError, Principal, Role

_PBKDF2_ITERATIONS = 310_000
_PBKDF2_ALGORITHM = "sha256"
_API_KEY_ENV_PREFIX = "fs_live_"
_FORBIDDEN_AUDIT_KEYS = frozenset(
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
        "prompt",
        "prompts",
        "messages",
        "content",
        "text",
        "answer",
        "dsn",
        "database_url",
    }
)

ROLE_PERMISSIONS: dict[Role, frozenset[str]] = {
    "viewer": frozenset(
        {
            "retrieval:read",
            "documents:read",
            "evaluation:read",
            "gateway:read",
            "agents:read",
        }
    ),
    "analyst": frozenset(
        {
            "retrieval:read",
            "documents:read",
            "documents:write",
            "evaluation:read",
            "evaluation:write",
            "gateway:read",
            "gateway:chat",
            "agents:read",
            "agents:write",
            "observability:read",
        }
    ),
    "admin": frozenset(
        {
            "retrieval:read",
            "documents:read",
            "documents:write",
            "documents:delete",
            "evaluation:read",
            "evaluation:write",
            "gateway:read",
            "gateway:chat",
            "agents:read",
            "agents:write",
            "observability:read",
            "observability:manage",
            "admin:keys",
            "admin:quotas",
            "admin:audit",
            "admin:runs_purge",
        }
    ),
}


def has_permission(role: str, permission: str) -> bool:
    perms = ROLE_PERMISSIONS.get(role)  # type: ignore[arg-type]
    return bool(perms and permission in perms)


def hash_password(password: str, *, iterations: int = _PBKDF2_ITERATIONS) -> str:
    if not password or len(password) < 8:
        raise ValueError("password must be at least 8 characters")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(_PBKDF2_ALGORITHM, password.encode("utf-8"), salt, iterations)
    salt_b64 = base64.urlsafe_b64encode(salt).decode("ascii")
    digest_b64 = base64.urlsafe_b64encode(digest).decode("ascii")
    return f"pbkdf2_sha256${iterations}${salt_b64}${digest_b64}"


def verify_password(password: str, stored_hash: str) -> bool:
    if not password or not stored_hash:
        return False
    try:
        scheme, iter_raw, salt_b64, digest_b64 = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_raw)
        salt = base64.urlsafe_b64decode(salt_b64.encode("ascii"))
        expected = base64.urlsafe_b64decode(digest_b64.encode("ascii"))
    except (ValueError, TypeError):
        return False
    candidate = hashlib.pbkdf2_hmac(_PBKDF2_ALGORITHM, password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(candidate, expected)


def generate_api_key() -> tuple[str, str, str]:
    """Return ``(raw_key, key_prefix, key_hash)``. Store only prefix and hash."""
    prefix = secrets.token_hex(4)  # 8 hex chars
    secret_part = secrets.token_urlsafe(24)
    raw_key = f"{_API_KEY_ENV_PREFIX}{prefix}_{secret_part}"
    return raw_key, prefix, hash_api_key(raw_key)


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def extract_key_prefix(raw_key: str) -> str | None:
    if not raw_key or not raw_key.startswith(_API_KEY_ENV_PREFIX):
        return None
    rest = raw_key[len(_API_KEY_ENV_PREFIX) :]
    prefix, sep, secret_part = rest.partition("_")
    if not sep or len(prefix) != 8 or not secret_part:
        return None
    return prefix


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode((segment + padding).encode("ascii"))


def issue_jwt(principal: Principal, secret: str, *, ttl_seconds: int = 28_800) -> str:
    if len(secret) < 32:
        raise ValueError("JWT secret must contain at least 32 characters")
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": principal.user_id,
        "org_id": principal.org_id,
        "org_slug": principal.org_slug,
        "org_name": principal.org_name,
        "role": principal.role,
        "email": principal.email,
        "iat": now,
        "exp": now + ttl_seconds,
        "jti": str(uuid.uuid4()),
    }
    encoded_header = _b64url_encode(
        json.dumps(header, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )
    encoded_payload = _b64url_encode(
        json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )
    signing_input = f"{encoded_header}.{encoded_payload}".encode("ascii")
    signature = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{encoded_header}.{encoded_payload}.{_b64url_encode(signature)}"


def verify_jwt(token: str, secret: str) -> dict[str, Any]:
    if not token or not secret or len(secret) < 32:
        raise AuthenticationError("Invalid session token.")
    parts = token.split(".")
    if len(parts) != 3:
        raise AuthenticationError("Malformed session token.")
    encoded_header, encoded_payload, encoded_sig = parts
    try:
        header = json.loads(_b64url_decode(encoded_header))
        if header.get("alg") != "HS256":
            raise AuthenticationError("Unsupported token algorithm.")
        signing_input = f"{encoded_header}.{encoded_payload}".encode("ascii")
        expected_sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
        provided_sig = _b64url_decode(encoded_sig)
        if not hmac.compare_digest(expected_sig, provided_sig):
            raise AuthenticationError("Invalid token signature.")
        payload = json.loads(_b64url_decode(encoded_payload))
    except AuthenticationError:
        raise
    except Exception as exc:
        raise AuthenticationError("Invalid session token.") from exc

    exp = payload.get("exp")
    if not isinstance(exp, (int, float)) or exp <= time.time():
        raise AuthenticationError("Session token has expired.")
    if not payload.get("sub") or not payload.get("org_id") or payload.get("role") not in ROLE_PERMISSIONS:
        raise AuthenticationError("Session token claims are incomplete.")
    return payload


def sanitize_audit_metadata(metadata: dict[str, Any] | None) -> dict[str, Any]:
    """Strip secrets, credentials, raw prompts, and raw filing text from audit metadata."""
    if not metadata:
        return {}
    return _sanitize_mapping(metadata)


def _sanitize_mapping(mapping: dict[str, Any]) -> dict[str, Any]:
    cleaned: dict[str, Any] = {}
    for key, value in mapping.items():
        lowered = str(key).lower().strip()
        if lowered in _FORBIDDEN_AUDIT_KEYS or any(
            frag in lowered for frag in ("password", "secret", "token", "key_hash", "raw_key", "dsn")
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
