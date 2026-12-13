"""Provider-neutral request, response, stream, and error types."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from typing import Any, Literal


class UsageProvenance(StrEnum):
    REPORTED = "reported"
    ESTIMATED = "estimated"
    UNAVAILABLE = "unavailable"


class ErrorCategory(StrEnum):
    CONFIGURATION = "configuration"
    AUTHENTICATION = "authentication"
    RATE_LIMIT = "rate_limit"
    TIMEOUT = "timeout"
    UNAVAILABLE = "unavailable"
    INVALID_REQUEST = "invalid_request"
    INTERNAL = "internal"


@dataclass(frozen=True)
class ChatMessage:
    role: Literal["system", "user", "assistant", "tool"]
    content: str


@dataclass(frozen=True)
class Usage:
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    provenance: UsageProvenance = UsageProvenance.UNAVAILABLE

    def __post_init__(self) -> None:
        for name in ("input_tokens", "output_tokens", "total_tokens"):
            value = getattr(self, name)
            if value is not None and value < 0:
                raise ValueError(f"{name} must be non-negative")
        if (
            self.total_tokens is None
            and self.input_tokens is not None
            and self.output_tokens is not None
        ):
            object.__setattr__(self, "total_tokens", self.input_tokens + self.output_tokens)


@dataclass(frozen=True)
class Cost:
    amount: Decimal | None = None
    currency: str | None = None
    price_table_version: str | None = None
    provenance: UsageProvenance = UsageProvenance.UNAVAILABLE


@dataclass(frozen=True)
class Attempt:
    provider_id: str
    model_id: str
    outcome: str
    duration_ms: float
    error_category: ErrorCategory | None = None


@dataclass(frozen=True)
class ChatRequest:
    messages: tuple[ChatMessage, ...]
    temperature: float | None = None
    max_output_tokens: int | None = None
    stop: tuple[str, ...] = ()
    correlation_id: str | None = None
    deadline_seconds: float | None = None

    def __post_init__(self) -> None:
        if not self.messages:
            raise ValueError("ChatRequest requires at least one message")
        if self.max_output_tokens is not None and self.max_output_tokens <= 0:
            raise ValueError("max_output_tokens must be positive")
        if self.deadline_seconds is not None and self.deadline_seconds <= 0:
            raise ValueError("deadline_seconds must be positive")


@dataclass(frozen=True)
class ChatResponse:
    content: str
    provider_id: str
    model_id: str
    finish_reason: str | None = None
    usage: Usage = field(default_factory=Usage)
    cost: Cost = field(default_factory=Cost)
    attempts: tuple[Attempt, ...] = ()
    raw_metadata: dict[str, Any] = field(default_factory=dict, compare=False, repr=False)


@dataclass(frozen=True)
class StreamEvent:
    event_type: Literal["text", "complete", "error"]
    sequence: int
    text: str | None = None
    response: ChatResponse | None = None
    error: ProviderError | None = None


class ProviderError(Exception):
    """Sanitized, provider-neutral error. Never stores raw SDK exception text."""

    def __init__(
        self,
        category: ErrorCategory,
        message: str,
        *,
        provider_id: str | None = None,
        model_id: str | None = None,
        retryable: bool = False,
        uncertain_outcome: bool = False,
    ) -> None:
        super().__init__(message)
        self.category = category
        self.safe_message = message
        self.provider_id = provider_id
        self.model_id = model_id
        self.retryable = retryable
        self.uncertain_outcome = uncertain_outcome


def usage_from_counts(input_tokens: int | None, output_tokens: int | None) -> Usage:
    if input_tokens is None and output_tokens is None:
        return Usage()
    return Usage(
        input_tokens=input_tokens, output_tokens=output_tokens, provenance=UsageProvenance.REPORTED
    )
