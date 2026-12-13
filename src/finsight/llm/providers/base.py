"""Provider adapter protocol and common sanitized error translation."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Protocol

from finsight.llm.types import ChatRequest, ChatResponse, ErrorCategory, ProviderError, StreamEvent


class ChatProvider(Protocol):
    provider_id: str
    model_id: str

    def complete(self, request: ChatRequest) -> ChatResponse: ...

    def stream(self, request: ChatRequest) -> AsyncIterator[StreamEvent]: ...


def safe_provider_error(exc: Exception, provider_id: str, model_id: str) -> ProviderError:
    """Map SDK failures by type/name without copying their potentially sensitive text."""
    name = type(exc).__name__.lower()
    if "auth" in name or "permission" in name:
        return ProviderError(
            ErrorCategory.AUTHENTICATION,
            "Provider authentication failed.",
            provider_id=provider_id,
            model_id=model_id,
        )
    if "rate" in name or "quota" in name:
        return ProviderError(
            ErrorCategory.RATE_LIMIT,
            "Provider rate limit reached.",
            provider_id=provider_id,
            model_id=model_id,
            retryable=True,
        )
    if "timeout" in name or isinstance(exc, TimeoutError):
        return ProviderError(
            ErrorCategory.TIMEOUT,
            "Provider request timed out.",
            provider_id=provider_id,
            model_id=model_id,
            retryable=True,
            uncertain_outcome=True,
        )
    if "badrequest" in name or "invalidrequest" in name or "validation" in name:
        return ProviderError(
            ErrorCategory.INVALID_REQUEST,
            "Provider rejected the request.",
            provider_id=provider_id,
            model_id=model_id,
        )
    if "connection" in name or "unavailable" in name or "servererror" in name:
        return ProviderError(
            ErrorCategory.UNAVAILABLE,
            "Provider is temporarily unavailable.",
            provider_id=provider_id,
            model_id=model_id,
            retryable=True,
        )
    return ProviderError(
        ErrorCategory.INTERNAL,
        "Provider request failed.",
        provider_id=provider_id,
        model_id=model_id,
    )
