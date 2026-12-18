"""Optional AWS Secrets Manager startup loader (Floci & real AWS compatible)."""

from __future__ import annotations

import json
import logging
import os
from collections.abc import MutableMapping
from typing import Any

_logger = logging.getLogger(__name__)

ALLOWED_SECRET_KEYS: tuple[str, ...] = (
    "AUTH_JWT_SECRET",
    "ENTERPRISE_DATABASE_URL",
    "AGENT_RUN_DATABASE_URL",
    "OBSERVABILITY_DATABASE_URL",
    "REDIS_URL",
    "S3_ARTIFACTS_BUCKET",
    "S3_BACKUPS_BUCKET",
)


class SecretsLoadError(RuntimeError):
    """Raised when SECRETS_MANAGER_SECRET_ID is set but cannot be read or parsed."""


def load_startup_secrets(
    *,
    client: Any | None = None,
    environ: MutableMapping[str, str] | None = None,
) -> list[str]:
    """Load non-secret-logged runtime env vars from Secrets Manager when configured.

    Populates only keys in ``ALLOWED_SECRET_KEYS`` that are not already set in
    ``environ``. Returns an empty list immediately when ``SECRETS_MANAGER_SECRET_ID``
    is unset.
    """
    env = os.environ if environ is None else environ
    secret_id = (env.get("SECRETS_MANAGER_SECRET_ID") or "").strip()
    if not secret_id:
        return []

    sm_client = client
    if sm_client is None:
        try:
            import boto3
        except ImportError as exc:
            raise SecretsLoadError(
                "boto3 is required when SECRETS_MANAGER_SECRET_ID is set"
            ) from exc
        endpoint_url = (env.get("AWS_ENDPOINT_URL") or "").strip() or None
        region_name = (env.get("AWS_REGION") or "us-east-1").strip()
        access_key = (env.get("AWS_ACCESS_KEY_ID") or ("test" if endpoint_url else "")).strip()
        secret_key = (env.get("AWS_SECRET_ACCESS_KEY") or ("test" if endpoint_url else "")).strip()
        kwargs: dict[str, Any] = {"region_name": region_name}
        if endpoint_url:
            kwargs["endpoint_url"] = endpoint_url
        if access_key and secret_key:
            kwargs["aws_access_key_id"] = access_key
            kwargs["aws_secret_access_key"] = secret_key
        sm_client = boto3.client("secretsmanager", **kwargs)

    try:
        response = sm_client.get_secret_value(SecretId=secret_id)
    except Exception as exc:
        raise SecretsLoadError(
            f"Failed to fetch startup secret '{secret_id}': {type(exc).__name__}"
        ) from exc

    raw = response.get("SecretString")
    if not raw or not isinstance(raw, str):
        raise SecretsLoadError(f"Secret '{secret_id}' does not contain a SecretString JSON payload")

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SecretsLoadError(f"Secret '{secret_id}' contains invalid JSON") from exc

    if not isinstance(payload, dict):
        raise SecretsLoadError(f"Secret '{secret_id}' JSON payload must be an object")

    populated: list[str] = []
    for key in ALLOWED_SECRET_KEYS:
        if (env.get(key) or "").strip():
            continue
        value = payload.get(key)
        if value is not None and str(value).strip():
            env[key] = str(value).strip()
            populated.append(key)

    _logger.info("startup secrets loaded secret_id=%s populated=%d", secret_id, len(populated))
    return populated
