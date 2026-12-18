"""Bounded, server-authorized financial research workflows."""

from __future__ import annotations

import json
import logging
import threading
import time
import uuid
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from threading import Event, RLock
from typing import Any, Literal, Protocol

from finsight.tools.citation_formatter import format_citations
from finsight.tools.financial_calculator import calculate_growth_rate, calculate_margin

Workflow = Literal["research", "comparison"]
RunStatus = Literal[
    "queued", "running", "retrieving", "synthesizing", "completed", "failed", "cancelled"
]
_ALLOWED_TRANSITIONS: dict[str, frozenset[str]] = {
    "queued": frozenset({"running", "cancelled", "failed"}),
    "running": frozenset({"retrieving", "synthesizing", "completed", "failed", "cancelled"}),
    "retrieving": frozenset({"retrieving", "synthesizing", "completed", "failed", "cancelled"}),
    "synthesizing": frozenset({"completed", "failed", "cancelled"}),
    "completed": frozenset(),
    "failed": frozenset(),
    "cancelled": frozenset(),
}
ALLOWED_TOOLS = frozenset({"retrieve_evidence", "calculate_growth_rate", "calculate_margin"})
MAX_SCOPES = 4
MAX_EVIDENCE_PER_SCOPE = 8
MAX_STEPS = 12
MAX_RUNTIME_SECONDS = 300
TERMINAL_STATUSES = frozenset({"completed", "failed", "cancelled"})
CANCELLABLE_STATUSES = frozenset({"queued", "running", "retrieving", "synthesizing"})
INTERRUPTED_ERROR = "Run interrupted because the API process stopped before it finished."
_CANCEL_POLL_SECONDS = 0.1
_logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RunRequest:
    workflow: Workflow
    query: str
    scopes: tuple[dict[str, Any], ...] = ()
    calculations: tuple[dict[str, Any], ...] = ()
    provider_id: str | None = None
    model_id: str | None = None
    mode: str = "hybrid"
    top_k: int = 5
    max_steps: int = 8
    deadline_seconds: int = 120

    def validate(self) -> None:
        if not self.query.strip() or len(self.query) > 2000:
            raise ValueError("query must contain 1–2000 characters")
        if self.workflow not in {"research", "comparison"}:
            raise ValueError("unsupported workflow")
        if self.workflow == "comparison" and len(self.scopes) < 2:
            raise ValueError("comparison requires at least two scopes")
        if len(self.scopes) > MAX_SCOPES:
            raise ValueError(f"at most {MAX_SCOPES} scopes are allowed")
        if not 1 <= self.top_k <= MAX_EVIDENCE_PER_SCOPE:
            raise ValueError(f"top_k must be between 1 and {MAX_EVIDENCE_PER_SCOPE}")
        if not 1 <= self.max_steps <= MAX_STEPS:
            raise ValueError(f"max_steps must be between 1 and {MAX_STEPS}")
        if not 1 <= self.deadline_seconds <= MAX_RUNTIME_SECONDS:
            raise ValueError(f"deadline_seconds must be between 1 and {MAX_RUNTIME_SECONDS}")
        for calculation in self.calculations:
            if calculation.get("tool") not in {"calculate_growth_rate", "calculate_margin"}:
                raise PermissionError("requested calculator is not authorized")
            if set(calculation) != {"tool", "numerator", "denominator"} and calculation["tool"] == "calculate_margin":
                raise ValueError("margin requires numerator and denominator")
            if calculation["tool"] == "calculate_growth_rate" and set(calculation) != {"tool", "start_value", "end_value"}:
                raise ValueError("growth requires start_value and end_value")

    def fingerprint(self) -> str:
        """Stable request identity used to detect idempotency-key reuse across restarts."""
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":"), default=str)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["scopes"] = list(self.scopes)
        data["calculations"] = list(self.calculations)
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RunRequest:
        known = {name: data[name] for name in cls.__dataclass_fields__ if name in data}
        known["scopes"] = tuple(known.get("scopes") or ())
        known["calculations"] = tuple(known.get("calculations") or ())
        return cls(**known)


@dataclass
class AgentRun:
    run_id: str
    request: RunRequest
    status: RunStatus = "queued"
    org_id: str = "__local__"
    user_id: str | None = None
    trace_id: str | None = None
    correlation_id: str | None = None
    trace: list[dict[str, Any]] = field(default_factory=list)
    evidence: list[dict[str, Any]] = field(default_factory=list)
    calculations: list[dict[str, Any]] = field(default_factory=list)
    answer: str = ""
    error: str | None = None
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    cancel_event: Event = field(default_factory=Event, repr=False)
    on_change: Callable[[AgentRun], None] | None = field(default=None, repr=False, compare=False)

    def transition(self, status: RunStatus) -> None:
        if status not in _ALLOWED_TRANSITIONS[self.status]:
            raise ValueError(f"invalid run status transition: {self.status} -> {status}")
        self.status = status
        self.touch()

    def touch(self) -> None:
        """Record a state change and notify the durable store, if one is attached."""
        self.updated_at = time.time()
        if self.on_change is not None:
            self.on_change(self)

    def snapshot(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "org_id": self.org_id,
            "user_id": self.user_id,
            "trace_id": self.trace_id,
            "correlation_id": self.correlation_id,
            "workflow": self.request.workflow,
            "query": self.request.query,
            "status": self.status,
            "trace": list(self.trace),
            "evidence": list(self.evidence),
            "calculations": list(self.calculations),
            "answer": self.answer,
            "error": self.error,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


class AgentRuntime:
    """Execute only allowlisted tools with explicit step/deadline limits."""

    def __init__(self, retrieve: Callable[..., dict], synthesize: Callable[..., str]) -> None:
        self.retrieve = retrieve
        self.synthesize = synthesize

    def execute(self, run: AgentRun) -> dict[str, Any]:
        request = run.request
        request.validate()
        deadline = time.monotonic() + request.deadline_seconds
        steps = 0
        run.transition("running")
        self._trace(run, "started", "Workflow execution started.")
        scopes = request.scopes or ({},)
        for index, scope in enumerate(scopes, start=1):
            self._check_limits(run, deadline, steps + 1, request.max_steps)
            steps += 1
            run.transition("retrieving")
            self._trace(run, "retrieving", f"Retrieving evidence for scope {index} of {len(scopes)}.")
            filters = scope.get("filters", {})
            if scope.get("ticker"):
                filters = {**filters, "ticker": scope["ticker"]}
            if scope.get("fiscal_year"):
                filters = {**filters, "fiscal_year": scope["fiscal_year"]}
            response = self._invoke_tool("retrieve_evidence", request, filters)
            for result in response.get("results", [])[: request.top_k]:
                run.evidence.append({**result, "scope": scope or {"label": "research"}})
        if run.cancel_event.is_set():
            run.transition("cancelled")
            self._trace(run, "cancelled", "Run cancelled by request.")
            return run.snapshot()
        for calculation in request.calculations:
            self._check_limits(run, deadline, steps + 1, request.max_steps)
            steps += 1
            name = calculation["tool"]
            args = {key: value for key, value in calculation.items() if key != "tool"}
            value = self._invoke_tool(name, request, args)
            run.calculations.append({"tool": name, "inputs": args, "result_percent": value})
        if not run.evidence:
            run.answer = "I could not find supporting filing evidence, so I cannot provide a grounded answer."
            run.transition("completed")
            self._trace(run, "abstained", "No supporting evidence was found.")
            return run.snapshot()
        self._check_limits(run, deadline, steps + 1, request.max_steps)
        run.transition("synthesizing")
        self._trace(run, "synthesizing", "Preparing an answer from retrieved evidence.")
        answer = self._synthesize_cancellable(run, deadline)
        run.answer = format_citations(answer, run.evidence)
        run.transition("completed")
        self._trace(run, "completed", "Workflow completed with cited evidence.")
        return run.snapshot()

    def _synthesize_cancellable(self, run: AgentRun, deadline: float) -> str:
        """Run synthesis in a helper thread so cancellation and deadlines apply mid-call.

        A synchronous provider request cannot be interrupted safely, so on cancellation
        or timeout the in-flight call is abandoned and its eventual result discarded.
        """
        outcome: dict[str, Any] = {}
        finished = Event()

        def target() -> None:
            try:
                outcome["value"] = self.synthesize(
                    run.request, run.evidence, run.calculations, deadline
                )
            except BaseException as exc:  # noqa: BLE001 - re-raised in the run thread.
                outcome["error"] = exc
            finally:
                finished.set()

        worker = threading.Thread(
            target=target, name=f"finsight-synth-{run.run_id[:8]}", daemon=True
        )
        worker.start()
        while not finished.wait(_CANCEL_POLL_SECONDS):
            if run.cancel_event.is_set():
                raise InterruptedError("run cancelled")
            if time.monotonic() > deadline:
                raise TimeoutError("execution deadline exceeded")
        if "error" in outcome:
            raise outcome["error"]
        if run.cancel_event.is_set():
            raise InterruptedError("run cancelled")
        return outcome["value"]

    def _invoke_tool(self, name: str, request: RunRequest, argument: Any) -> Any:
        if name not in ALLOWED_TOOLS:
            raise PermissionError("tool is not authorized")
        if name == "retrieve_evidence":
            return self.retrieve(request.query, request.mode, request.top_k, argument)
        if name == "calculate_margin":
            return calculate_margin.invoke(argument)
        if name == "calculate_growth_rate":
            return calculate_growth_rate.invoke(argument)
        raise PermissionError("tool is not authorized")

    @staticmethod
    def _check_limits(run: AgentRun, deadline: float, next_step: int, max_steps: int) -> None:
        if run.cancel_event.is_set():
            raise InterruptedError("run cancelled")
        if next_step > max_steps:
            raise RuntimeError("execution step limit exceeded")
        if time.monotonic() > deadline:
            raise TimeoutError("execution deadline exceeded")

    @staticmethod
    def _trace(run: AgentRun, phase: str, detail: str) -> None:
        run.trace.append({"sequence": len(run.trace) + 1, "phase": phase, "detail": detail})
        run.touch()


class RunRepository(Protocol):
    """Durable storage for agent runs (see ``finsight.runtime.postgres_store``)."""

    def insert(self, run: AgentRun, idempotency_key: str, fingerprint: str) -> bool:
        """Insert a new run; return False if (org_id, idempotency_key) already exists."""

    def save(self, run: AgentRun) -> None:
        """Persist the run's current mutable state."""

    def load(self, run_id: str, org_id: str | None = None) -> AgentRun | None: ...

    def find_by_idempotency_key(
        self, idempotency_key: str, org_id: str = "__local__"
    ) -> tuple[AgentRun, str] | None:
        """Return the stored run and request fingerprint for an org-scoped idempotency key."""

    def mark_interrupted(self, error: str) -> int:
        """Fail runs left non-terminal by a previous process; return how many changed."""

    def purge_expired(self, org_id: str, older_than_epoch: float) -> int:
        """Delete terminal runs for an org older than ``older_than_epoch``."""


class AgentRunStore:
    """Thread-safe run and idempotency registry.

    Live runs are kept in memory so their cancel events can be signalled. When a
    ``RunRepository`` is supplied, every state change is written through to it, runs
    can be read back after an API restart, and idempotency keys survive restarts.
    """

    def __init__(
        self,
        repository: RunRepository | None = None,
        *,
        mark_interrupted_on_init: bool = True,
    ) -> None:
        self._lock = RLock()
        self._runs: dict[str, AgentRun] = {}
        self._idempotency: dict[tuple[str, str], tuple[str, str]] = {}
        self._repository = repository
        if repository is not None and mark_interrupted_on_init:
            repository.mark_interrupted(INTERRUPTED_ERROR)

    @property
    def backend(self) -> str:
        return "memory" if self._repository is None else "postgres"

    def create(
        self,
        request: RunRequest,
        idempotency_key: str,
        *,
        org_id: str = "__local__",
        user_id: str | None = None,
    ) -> tuple[AgentRun, bool]:
        request.validate()
        if not idempotency_key or len(idempotency_key) > 128:
            raise ValueError("idempotency key must contain 1–128 characters")
        fingerprint = request.fingerprint()
        with self._lock:
            existing = self._find_existing(idempotency_key, org_id=org_id)
            if existing:
                run, stored_fingerprint = existing
                if stored_fingerprint != fingerprint:
                    raise ValueError("idempotency key was already used for a different request")
                return run, False
            run = AgentRun(
                run_id=str(uuid.uuid4()),
                request=request,
                org_id=org_id,
                user_id=user_id,
            )
            if self._repository is not None:
                if not self._repository.insert(run, idempotency_key, fingerprint):
                    # Another process claimed this key first; resolve against its record.
                    existing = self._repository.find_by_idempotency_key(
                        idempotency_key, org_id=org_id
                    )
                    if existing is None or existing[1] != fingerprint:
                        raise ValueError(
                            "idempotency key was already used for a different request"
                        )
                    return existing[0], False
                run.on_change = self._persist
            self._runs[run.run_id] = run
            self._idempotency[(org_id, idempotency_key)] = (run.run_id, fingerprint)
            return run, True

    def _find_existing(
        self, idempotency_key: str, *, org_id: str = "__local__"
    ) -> tuple[AgentRun, str] | None:
        cached = self._idempotency.get((org_id, idempotency_key))
        if cached:
            run = self._runs.get(cached[0]) or self.get(cached[0], org_id=org_id)
            if run is not None:
                return run, cached[1]
        if self._repository is not None:
            return self._repository.find_by_idempotency_key(idempotency_key, org_id=org_id)
        return None

    def get(self, run_id: str, *, org_id: str | None = None) -> AgentRun | None:
        with self._lock:
            run = self._runs.get(run_id)
            if run is not None:
                if org_id is not None and run.org_id != org_id:
                    return None
                return run
            if self._repository is not None:
                run = self._repository.load(run_id, org_id=org_id)
                if run is not None and org_id is not None and run.org_id != org_id:
                    return None
                return run
            return None

    def save(self, run: AgentRun) -> None:
        """Explicitly persist a run (used after fields change outside a transition)."""
        run.updated_at = time.time()
        self._persist(run)

    def _persist(self, run: AgentRun) -> None:
        # A storage outage must not crash an in-flight run or leak details to the
        # client; the run continues in memory and the failure is logged without content.
        if self._repository is None:
            return
        try:
            self._repository.save(run)
        except Exception as exc:  # noqa: BLE001
            _logger.warning(
                "agent run persistence failed run_id=%s error=%s", run.run_id, type(exc).__name__
            )

    def cancel(self, run_id: str, *, org_id: str | None = None) -> AgentRun | None:
        with self._lock:
            run = self.get(run_id, org_id=org_id)
            if run and run.status in CANCELLABLE_STATUSES:
                run.cancel_event.set()
            return run

    def purge_expired(self, org_id: str, older_than_epoch: float) -> int:
        """Delete terminal runs for ``org_id`` updated before ``older_than_epoch``."""
        with self._lock:
            expired_ids = [
                run_id
                for run_id, run in self._runs.items()
                if run.org_id == org_id
                and run.status in TERMINAL_STATUSES
                and run.updated_at < older_than_epoch
            ]
            for run_id in expired_ids:
                del self._runs[run_id]
            for key, value in list(self._idempotency.items()):
                if key[0] == org_id and value[0] in expired_ids:
                    del self._idempotency[key]
            if self._repository is not None:
                return self._repository.purge_expired(org_id, older_than_epoch)
            return len(expired_ids)

    def release(self, run_id: str) -> None:
        """Drop a finished run from memory; it stays readable from the repository."""
        if self._repository is None:
            return
        with self._lock:
            run = self._runs.get(run_id)
            if run is not None and run.status in TERMINAL_STATUSES:
                del self._runs[run_id]

    def detach(self, run_id: str) -> None:
        """Evict a queued run from local memory when delegated to an external worker."""
        if self._repository is None:
            return
        with self._lock:
            self._runs.pop(run_id, None)
