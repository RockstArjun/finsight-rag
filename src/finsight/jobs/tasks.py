"""Synchronous RQ worker task entrypoints."""

from __future__ import annotations

from threading import Event, Thread
from typing import Literal, cast

from finsight.enterprise.models import Principal, Role
from finsight.jobs.queue import RedisJobBackend, get_job_backend
from finsight.observability.context import reset_correlation_id, set_correlation_id


def _build_worker_principal(
    *, org_id: str, user_id: str | None, role: str | None, auth_type: str | None
) -> Principal | None:
    if org_id == "__local__" or not role:
        return None
    normalized_role = cast(Role, role)
    normalized_auth = cast(Literal["jwt", "api_key", "local"], auth_type or "jwt")
    return Principal(
        org_id=org_id,
        org_slug=org_id,
        org_name=org_id,
        role=normalized_role,
        auth_type=normalized_auth,
        user_id=user_id,
    )


def execute_agent_run_task(
    *,
    run_id: str,
    org_id: str,
    user_id: str | None,
    role: str | None,
    auth_type: str | None,
    correlation_id: str,
) -> None:
    """Execute a persisted AgentRun inside an RQ worker process."""
    from finsight.api import services

    token = set_correlation_id(correlation_id)
    backend = get_job_backend()
    stop_watch = Event()
    watcher: Thread | None = None
    try:
        store = services._get_agent_store()
        run = store.get(run_id, org_id=org_id)
        if run is None or run.status in {"completed", "failed", "cancelled"}:
            return
        if backend.is_cancelled(run_id):
            run.error = "Run cancelled."
            run.transition("cancelled")
            store.save(run)
            return

        def _watch_cancel() -> None:
            while not stop_watch.wait(0.2):
                if backend.is_cancelled(run_id):
                    run.cancel_event.set()
                    return

        watcher = Thread(target=_watch_cancel, daemon=True, name=f"cancel-watch-{run_id[:8]}")
        watcher.start()

        principal = _build_worker_principal(
            org_id=org_id, user_id=user_id, role=role, auth_type=auth_type
        )
        services.execute_persisted_agent_run(
            run,
            org_id=org_id,
            user_id=user_id,
            principal=principal,
            correlation_id=correlation_id,
        )
    finally:
        stop_watch.set()
        if watcher is not None:
            watcher.join(timeout=1.0)
        reset_correlation_id(token)


def execute_evaluation_task(
    *,
    job_id: str,
    modes: list[str],
    candidate_k: int,
    correlation_id: str,
) -> None:
    """Execute a retrieval evaluation benchmark inside an RQ worker process."""
    from finsight.api import services

    token = set_correlation_id(correlation_id)
    backend = get_job_backend()
    redis_backend = backend if isinstance(backend, RedisJobBackend) else None
    try:
        services._run_evaluation_job(job_id, list(modes), candidate_k, redis_backend=redis_backend)
    finally:
        if redis_backend is not None:
            redis_backend.release_eval_lock()
        reset_correlation_id(token)
