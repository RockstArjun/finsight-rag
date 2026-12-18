"""Job backend abstraction switching between inline executors and Redis RQ queues."""

from __future__ import annotations

import json
import logging
import os
from collections.abc import Callable
from threading import Lock
from typing import Any, Literal, Protocol

_logger = logging.getLogger(__name__)

AGENT_QUEUE_NAME = "finsight-agent"
EVAL_QUEUE_NAME = "finsight-eval"
_CANCEL_KEY_PREFIX = "finsight:agent:cancel:"
_EVAL_LOCK_KEY = "finsight:eval:lock"
_EVAL_STATE_KEY = "finsight:eval:job_state"

JobBackendMode = Literal["inline", "redis"]

_backend_lock = Lock()
_job_backend: JobBackend | None = None


def job_backend_mode() -> JobBackendMode:
    """Read `JOB_BACKEND` (`inline` default or `redis`)."""
    raw = (os.getenv("JOB_BACKEND") or "inline").strip().lower()
    if raw == "inline":
        return "inline"
    if raw == "redis":
        return "redis"
    raise ValueError(f"Unsupported JOB_BACKEND '{raw}'; expected 'inline' or 'redis'.")


def resolve_redis_url() -> str:
    """Resolve `REDIS_URL` from environment or local `.env`."""
    val = (os.getenv("REDIS_URL") or "").strip()
    if not val:
        try:
            from dotenv import dotenv_values

            val = (dotenv_values(".env").get("REDIS_URL") or "").strip()
        except ImportError:
            val = ""
    return val or "redis://127.0.0.1:6379/0"


class JobBackend(Protocol):
    """Protocol implemented by inline and Redis/RQ job backends."""

    @property
    def mode(self) -> JobBackendMode: ...

    def enqueue_agent_run(
        self,
        *,
        run_id: str,
        org_id: str,
        user_id: str | None,
        role: str | None,
        auth_type: str | None,
        correlation_id: str,
        run_fn: Callable[[], None] | None = None,
    ) -> str: ...

    def enqueue_evaluation(
        self,
        *,
        job_id: str,
        modes: list[str],
        candidate_k: int,
        correlation_id: str,
        run_fn: Callable[[], None] | None = None,
    ) -> str: ...

    def request_cancel(self, run_id: str) -> None: ...

    def is_cancelled(self, run_id: str) -> bool: ...


class InlineJobBackend:
    """In-process ThreadPoolExecutor backend preserving default inline execution behavior."""

    @property
    def mode(self) -> JobBackendMode:
        return "inline"

    def enqueue_agent_run(
        self,
        *,
        run_id: str,
        org_id: str,
        user_id: str | None,
        role: str | None,
        auth_type: str | None,
        correlation_id: str,
        run_fn: Callable[[], None] | None = None,
    ) -> str:
        del org_id, user_id, role, auth_type, correlation_id
        if run_fn is None:
            raise ValueError("InlineJobBackend requires run_fn")
        from finsight.api import services

        services._agent_executor.submit(run_fn)
        return f"inline-agent-{run_id}"

    def enqueue_evaluation(
        self,
        *,
        job_id: str,
        modes: list[str],
        candidate_k: int,
        correlation_id: str,
        run_fn: Callable[[], None] | None = None,
    ) -> str:
        del modes, candidate_k, correlation_id
        if run_fn is None:
            raise ValueError("InlineJobBackend requires run_fn")
        from finsight.api import services

        services._evaluation_executor.submit(run_fn)
        return f"inline-eval-{job_id}"

    def request_cancel(self, run_id: str) -> None:
        del run_id

    def is_cancelled(self, run_id: str) -> bool:
        del run_id
        return False


class RedisJobBackend:
    """Redis + RQ background queue backend for multi-process API/worker setups."""

    def __init__(self, redis_url: str | None = None, *, connection: Any | None = None) -> None:
        if connection is not None:
            self._conn = connection
        else:
            import redis

            self._conn = redis.Redis.from_url(redis_url or resolve_redis_url())

    @property
    def mode(self) -> JobBackendMode:
        return "redis"

    @property
    def connection(self) -> Any:
        return self._conn

    def ping(self) -> bool:
        return bool(self._conn.ping())

    def _queue(self, name: str):
        import rq

        return rq.Queue(name, connection=self._conn)

    def enqueue_agent_run(
        self,
        *,
        run_id: str,
        org_id: str,
        user_id: str | None,
        role: str | None,
        auth_type: str | None,
        correlation_id: str,
        run_fn: Callable[[], None] | None = None,
    ) -> str:
        del run_fn
        q = self._queue(AGENT_QUEUE_NAME)
        job = q.enqueue(
            "finsight.jobs.tasks.execute_agent_run_task",
            kwargs={
                "run_id": run_id,
                "org_id": org_id,
                "user_id": user_id,
                "role": role,
                "auth_type": auth_type,
                "correlation_id": correlation_id,
            },
            job_id=f"agent-{run_id}",
            job_timeout=600,
        )
        return str(job.id)

    def enqueue_evaluation(
        self,
        *,
        job_id: str,
        modes: list[str],
        candidate_k: int,
        correlation_id: str,
        run_fn: Callable[[], None] | None = None,
    ) -> str:
        del run_fn
        q = self._queue(EVAL_QUEUE_NAME)
        job = q.enqueue(
            "finsight.jobs.tasks.execute_evaluation_task",
            kwargs={
                "job_id": job_id,
                "modes": list(modes),
                "candidate_k": candidate_k,
                "correlation_id": correlation_id,
            },
            job_id=f"eval-{job_id}",
            job_timeout=3600,
        )
        return str(job.id)

    def request_cancel(self, run_id: str) -> None:
        self._conn.set(f"{_CANCEL_KEY_PREFIX}{run_id}", "1", ex=3600)
        try:
            from rq.job import Job

            job = Job.fetch(f"agent-{run_id}", connection=self._conn)
            job.cancel()
        except Exception as exc:  # noqa: BLE001 - job may already be running or gone.
            _logger.debug("rq cancel skipped run_id=%s err=%s", run_id, type(exc).__name__)

    def is_cancelled(self, run_id: str) -> bool:
        return bool(self._conn.get(f"{_CANCEL_KEY_PREFIX}{run_id}"))

    def try_acquire_eval_lock(self, job_id: str, *, ttl_seconds: int = 3600) -> bool:
        return bool(self._conn.set(_EVAL_LOCK_KEY, job_id, nx=True, ex=ttl_seconds))

    def release_eval_lock(self) -> None:
        self._conn.delete(_EVAL_LOCK_KEY)

    def set_eval_state(self, state: dict[str, Any]) -> None:
        self._conn.set(_EVAL_STATE_KEY, json.dumps(state), ex=86_400)

    def get_eval_state(self) -> dict[str, Any] | None:
        raw = self._conn.get(_EVAL_STATE_KEY)
        if not raw:
            return None
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8")
        return json.loads(raw)


def get_job_backend() -> JobBackend:
    """Return process singleton JobBackend configured by `JOB_BACKEND`."""
    global _job_backend
    desired = job_backend_mode()
    if _job_backend is not None and _job_backend.mode == desired:
        return _job_backend
    with _backend_lock:
        if _job_backend is None or _job_backend.mode != desired:
            _job_backend = RedisJobBackend() if desired == "redis" else InlineJobBackend()
        return _job_backend


def reset_job_backend() -> None:
    """Reset the cached backend instance (intended for unit/security tests)."""
    global _job_backend
    with _backend_lock:
        _job_backend = None
