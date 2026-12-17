"""Bounded, server-authorized financial research workflows."""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from threading import Event, RLock
from typing import Any, Literal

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


@dataclass
class AgentRun:
    run_id: str
    request: RunRequest
    status: RunStatus = "queued"
    trace: list[dict[str, Any]] = field(default_factory=list)
    evidence: list[dict[str, Any]] = field(default_factory=list)
    calculations: list[dict[str, Any]] = field(default_factory=list)
    answer: str = ""
    error: str | None = None
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    cancel_event: Event = field(default_factory=Event, repr=False)

    def transition(self, status: RunStatus) -> None:
        if status not in _ALLOWED_TRANSITIONS[self.status]:
            raise ValueError(f"invalid run status transition: {self.status} -> {status}")
        self.status = status
        self.updated_at = time.time()

    def snapshot(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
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
        answer = self.synthesize(request, run.evidence, run.calculations, deadline)
        run.answer = format_citations(answer, run.evidence)
        run.transition("completed")
        self._trace(run, "completed", "Workflow completed with cited evidence.")
        return run.snapshot()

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
        run.updated_at = time.time()


class AgentRunStore:
    """Thread-safe process-local run and idempotency registry."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._runs: dict[str, AgentRun] = {}
        self._idempotency: dict[str, tuple[str, str]] = {}

    def create(self, request: RunRequest, idempotency_key: str) -> tuple[AgentRun, bool]:
        request.validate()
        if not idempotency_key or len(idempotency_key) > 128:
            raise ValueError("idempotency key must contain 1–128 characters")
        fingerprint = repr(asdict(request))
        with self._lock:
            existing = self._idempotency.get(idempotency_key)
            if existing:
                if existing[1] != fingerprint:
                    raise ValueError("idempotency key was already used for a different request")
                return self._runs[existing[0]], False
            run = AgentRun(run_id=str(uuid.uuid4()), request=request)
            self._runs[run.run_id] = run
            self._idempotency[idempotency_key] = (run.run_id, fingerprint)
            return run, True

    def get(self, run_id: str) -> AgentRun | None:
        with self._lock:
            return self._runs.get(run_id)

    def cancel(self, run_id: str) -> AgentRun | None:
        with self._lock:
            run = self._runs.get(run_id)
            if run and run.status in {"queued", "running", "synthesizing"}:
                run.cancel_event.set()
            return run
