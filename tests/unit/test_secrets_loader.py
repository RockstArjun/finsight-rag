"""Unit tests for the optional AWS Secrets Manager startup loader."""

from __future__ import annotations

import json

import pytest

from finsight.config.secrets import SecretsLoadError, load_startup_secrets


class _StubSecretsClient:
    def __init__(self, payload: dict[str, object] | str, *, error: Exception | None = None):
        self.payload = payload
        self.error = error
        self.calls: list[str] = []

    def get_secret_value(self, *, SecretId: str) -> dict[str, object]:
        self.calls.append(SecretId)
        if self.error is not None:
            raise self.error
        if isinstance(self.payload, str):
            return {"SecretString": self.payload}
        return self.payload


def test_load_startup_secrets_noop_when_unset() -> None:
    env: dict[str, str] = {}
    assert load_startup_secrets(environ=env) == []


def test_load_startup_secrets_populates_only_missing_allowed_keys() -> None:
    env = {
        "SECRETS_MANAGER_SECRET_ID": "finsight/app",
        "REDIS_URL": "redis://explicit-override:6379/1",
    }
    client = _StubSecretsClient(
        {
            "SecretString": json.dumps(
                {
                    "AUTH_JWT_SECRET": "loaded-jwt",
                    "ENTERPRISE_DATABASE_URL": "postgresql://u:p@host:5432/finsight",
                    "REDIS_URL": "redis://ignored-when-set:6379/0",
                    "UNRELATED_ENV": "should-not-populate",
                }
            )
        }
    )
    populated = load_startup_secrets(client=client, environ=env)
    assert client.calls == ["finsight/app"]
    assert populated == ["AUTH_JWT_SECRET", "ENTERPRISE_DATABASE_URL"]
    assert env["AUTH_JWT_SECRET"] == "loaded-jwt"
    assert env["ENTERPRISE_DATABASE_URL"] == "postgresql://u:p@host:5432/finsight"
    assert env["REDIS_URL"] == "redis://explicit-override:6379/1"
    assert "UNRELATED_ENV" not in env


def test_load_startup_secrets_errors_cleanly() -> None:
    with pytest.raises(SecretsLoadError, match="Failed to fetch"):
        load_startup_secrets(
            client=_StubSecretsClient({}, error=RuntimeError("boom")),
            environ={"SECRETS_MANAGER_SECRET_ID": "finsight/app"},
        )
    with pytest.raises(SecretsLoadError, match="invalid JSON"):
        load_startup_secrets(
            client=_StubSecretsClient("{not-json"),
            environ={"SECRETS_MANAGER_SECRET_ID": "finsight/app"},
        )
    with pytest.raises(SecretsLoadError, match="must be an object"):
        load_startup_secrets(
            client=_StubSecretsClient("[]"),
            environ={"SECRETS_MANAGER_SECRET_ID": "finsight/app"},
        )
