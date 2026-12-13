"""Provider factory and bounded chat gateway."""

from __future__ import annotations

import asyncio
import concurrent.futures
import logging
import time
from collections.abc import AsyncIterator
from dataclasses import replace
from threading import Lock

from finsight.llm.config import GatewayConfig, ProviderConfig, load_gateway_config
from finsight.llm.pricing import calculate_cost
from finsight.llm.providers.base import ChatProvider
from finsight.llm.types import (
    Attempt,
    ChatRequest,
    ChatResponse,
    ErrorCategory,
    ProviderError,
    StreamEvent,
)

logger = logging.getLogger(__name__)
_sync_executor = concurrent.futures.ThreadPoolExecutor(
    max_workers=16, thread_name_prefix="finsight-llm"
)
_gateway_lock = Lock()
_gateway: ChatGateway | None = None


def _provider(config: ProviderConfig) -> ChatProvider:
    if not config.enabled:
        raise ProviderError(
            ErrorCategory.CONFIGURATION,
            f"Provider '{config.provider_id}' is disabled.",
            provider_id=config.provider_id,
            model_id=config.model_id,
        )
    if config.provider_id == "ollama":
        from finsight.llm.providers.ollama import OllamaProvider

        return OllamaProvider(config)
    if config.provider_id == "openai":
        from finsight.llm.providers.openai import OpenAIProvider

        return OpenAIProvider(config)
    if config.provider_id == "anthropic":
        from finsight.llm.providers.anthropic import AnthropicProvider

        return AnthropicProvider(config)
    if config.provider_id == "gemini":
        from finsight.llm.providers.gemini import GeminiProvider

        return GeminiProvider(config)
    raise ProviderError(
        ErrorCategory.CONFIGURATION, f"Unsupported provider '{config.provider_id}'."
    )


class ChatGateway:
    def __init__(
        self, config: GatewayConfig, adapters: dict[str, ChatProvider] | None = None
    ) -> None:
        self.config = config
        self._adapters = adapters if adapters is not None else {}
        self._adapter_lock = Lock()

    def _get(self, provider_id: str) -> ChatProvider:
        with self._adapter_lock:
            if provider_id not in self._adapters:
                provider_config = self.config.providers.get(provider_id)
                if provider_config is None:
                    raise ProviderError(
                        ErrorCategory.CONFIGURATION,
                        f"Provider '{provider_id}' is not configured.",
                        provider_id=provider_id,
                    )
                self._adapters[provider_id] = _provider(provider_config)
            return self._adapters[provider_id]

    def complete(self, request: ChatRequest, provider_id: str | None = None) -> ChatResponse:
        selected = provider_id or self.config.default_provider
        ordered = [selected]
        if selected == self.config.default_provider and self.config.fallback_provider:
            ordered.append(self.config.fallback_provider)
        attempts: list[Attempt] = []
        last_error: ProviderError | None = None
        total_deadline = (
            time.monotonic() + request.deadline_seconds if request.deadline_seconds else None
        )
        for candidate in ordered:
            for _ in range(self.config.max_attempts):
                adapter = self._get(candidate)
                started = time.perf_counter()
                try:
                    configured_timeout = self.config.providers[candidate].timeout_seconds
                    remaining = (
                        total_deadline - time.monotonic() if total_deadline else configured_timeout
                    )
                    if remaining <= 0:
                        raise ProviderError(
                            ErrorCategory.TIMEOUT,
                            "AI request exceeded its deadline.",
                            provider_id=candidate,
                            model_id=adapter.model_id,
                            retryable=True,
                            uncertain_outcome=True,
                        )
                    future = _sync_executor.submit(adapter.complete, request)
                    try:
                        response = future.result(timeout=min(configured_timeout, remaining))
                    except concurrent.futures.TimeoutError:
                        future.cancel()
                        raise ProviderError(
                            ErrorCategory.TIMEOUT,
                            "Provider request exceeded its deadline.",
                            provider_id=candidate,
                            model_id=adapter.model_id,
                            retryable=True,
                            uncertain_outcome=True,
                        ) from None
                    attempts.append(
                        Attempt(
                            candidate,
                            adapter.model_id,
                            "success",
                            (time.perf_counter() - started) * 1000,
                        )
                    )
                    cost = calculate_cost(
                        candidate, response.model_id, response.usage, self.config.pricing_path
                    )
                    result = replace(response, cost=cost, attempts=tuple(attempts))
                    logger.info(
                        "AI request completed",
                        extra={
                            "provider": candidate,
                            "model": response.model_id,
                            "attempts": len(attempts),
                            "duration_ms": sum(a.duration_ms for a in attempts),
                            "correlation_id": request.correlation_id,
                        },
                    )
                    return result
                except ProviderError as exc:
                    last_error = exc
                    attempts.append(
                        Attempt(
                            candidate,
                            adapter.model_id,
                            "failure",
                            (time.perf_counter() - started) * 1000,
                            exc.category,
                        )
                    )
                    if not exc.retryable or exc.uncertain_outcome:
                        break
                except Exception:  # noqa: BLE001 - Keep unexpected provider details out of errors and logs.
                    last_error = ProviderError(
                        ErrorCategory.INTERNAL,
                        "AI request failed unexpectedly.",
                        provider_id=candidate,
                        model_id=adapter.model_id,
                    )
                    attempts.append(
                        Attempt(
                            candidate,
                            adapter.model_id,
                            "failure",
                            (time.perf_counter() - started) * 1000,
                            ErrorCategory.INTERNAL,
                        )
                    )
                    break
            if last_error and (not last_error.retryable or last_error.uncertain_outcome):
                break
        if last_error:
            logger.warning(
                "AI request failed",
                extra={
                    "provider": last_error.provider_id,
                    "category": last_error.category.value,
                    "attempts": len(attempts),
                    "correlation_id": request.correlation_id,
                },
            )
            raise last_error
        raise ProviderError(
            ErrorCategory.UNAVAILABLE, "No configured provider completed the request."
        )

    async def stream(
        self, request: ChatRequest, provider_id: str | None = None
    ) -> AsyncIterator[StreamEvent]:
        selected = provider_id or self.config.default_provider
        ordered = [selected]
        if selected == self.config.default_provider and self.config.fallback_provider:
            ordered.append(self.config.fallback_provider)
        sequence = 0
        attempt_records: list[Attempt] = []
        last_error: ProviderError | None = None
        for candidate in ordered:
            for _ in range(self.config.max_attempts):
                adapter = self._get(candidate)
                started = time.perf_counter()
                text_started = False
                last_error = None
                try:
                    timeout = (
                        request.deadline_seconds or self.config.providers[candidate].timeout_seconds
                    )
                    async with asyncio.timeout(timeout):
                        async for event in adapter.stream(request):
                            if event.event_type == "error":
                                last_error = event.error or ProviderError(
                                    ErrorCategory.UNAVAILABLE,
                                    "Provider stream failed.",
                                    provider_id=candidate,
                                    model_id=adapter.model_id,
                                )
                                if not text_started:
                                    break
                                # Once user-visible text escaped, never restart on another provider.
                                sequence += 1
                                yield replace(event, sequence=sequence, error=last_error)
                                return
                            if event.event_type == "text" and event.text:
                                text_started = True
                                sequence += 1
                                yield replace(event, sequence=sequence)
                                continue
                            if event.event_type == "complete":
                                attempt_records.append(
                                    Attempt(
                                        candidate,
                                        adapter.model_id,
                                        "success",
                                        (time.perf_counter() - started) * 1000,
                                    )
                                )
                                response = event.response
                                if response:
                                    response = replace(
                                        response,
                                        cost=calculate_cost(
                                            candidate,
                                            response.model_id,
                                            response.usage,
                                            self.config.pricing_path,
                                        ),
                                        attempts=tuple(attempt_records),
                                    )
                                    event = replace(event, response=response)
                                sequence += 1
                                yield replace(event, sequence=sequence)
                                return
                except TimeoutError:
                    # A timed-out request may already have been billed; do not retry it automatically.
                    last_error = ProviderError(
                        ErrorCategory.TIMEOUT,
                        "Provider stream exceeded its deadline.",
                        provider_id=candidate,
                        model_id=adapter.model_id,
                        retryable=True,
                        uncertain_outcome=True,
                    )
                    if text_started:
                        sequence += 1
                        yield StreamEvent("error", sequence, error=last_error)
                        return
                if last_error is None:
                    last_error = ProviderError(
                        ErrorCategory.UNAVAILABLE,
                        "Provider stream ended without a completion event.",
                        provider_id=candidate,
                        model_id=adapter.model_id,
                    )
                attempt_records.append(
                    Attempt(
                        candidate,
                        adapter.model_id,
                        "failure",
                        (time.perf_counter() - started) * 1000,
                        last_error.category,
                    )
                )
                if not last_error.retryable or last_error.uncertain_outcome:
                    break
            if last_error and (not last_error.retryable or last_error.uncertain_outcome):
                break
        sequence += 1
        yield StreamEvent(
            "error",
            sequence,
            error=last_error
            or ProviderError(
                ErrorCategory.UNAVAILABLE, "No configured provider completed the stream."
            ),
        )


def create_gateway(
    config: GatewayConfig | None = None, adapters: dict[str, ChatProvider] | None = None
) -> ChatGateway:
    return ChatGateway(config or load_gateway_config(), adapters=adapters)


def get_gateway() -> ChatGateway:
    global _gateway
    with _gateway_lock:
        if _gateway is None:
            _gateway = create_gateway()
        return _gateway
