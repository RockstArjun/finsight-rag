"""Anthropic Messages API adapter with lazy optional SDK loading."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from finsight.llm.config import ProviderConfig
from finsight.llm.providers.base import safe_provider_error
from finsight.llm.types import (
    ChatRequest,
    ChatResponse,
    ErrorCategory,
    ProviderError,
    StreamEvent,
    usage_from_counts,
)


def _messages(request: ChatRequest) -> tuple[str | None, list[dict[str, Any]]]:
    system = "\n\n".join(m.content for m in request.messages if m.role == "system") or None
    turns = [
        {"role": "assistant" if m.role == "assistant" else "user", "content": m.content}
        for m in request.messages
        if m.role != "system"
    ]
    return system, turns


class AnthropicProvider:
    provider_id = "anthropic"

    def __init__(
        self, config: ProviderConfig, client: Any | None = None, async_client: Any | None = None
    ) -> None:
        import os

        self.config = config
        self.model_id = config.model_id
        key = os.getenv(config.credential_env or "ANTHROPIC_API_KEY")
        if client is None:
            if not key:
                raise ProviderError(
                    ErrorCategory.CONFIGURATION,
                    f"Set {config.credential_env or 'ANTHROPIC_API_KEY'} to use Anthropic.",
                    provider_id=self.provider_id,
                    model_id=self.model_id,
                )
            try:
                from anthropic import Anthropic
            except ImportError:
                raise ProviderError(
                    ErrorCategory.CONFIGURATION,
                    "Install the Anthropic extra: pip install -e '.[anthropic]'.",
                    provider_id=self.provider_id,
                    model_id=self.model_id,
                ) from None
            client = Anthropic(api_key=key, timeout=config.timeout_seconds)
        self.client = client
        if async_client is None and key:
            try:
                from anthropic import AsyncAnthropic

                async_client = AsyncAnthropic(api_key=key, timeout=config.timeout_seconds)
            except ImportError:
                async_client = None
        self.async_client = async_client

    def complete(self, request: ChatRequest) -> ChatResponse:
        system, messages = _messages(request)
        kwargs = {
            "model": self.model_id,
            "messages": messages,
            "max_tokens": request.max_output_tokens or 1024,
        }
        if system:
            kwargs["system"] = system
        if request.temperature is not None:
            kwargs["temperature"] = request.temperature
        if request.stop:
            kwargs["stop_sequences"] = list(request.stop)
        try:
            response = self.client.messages.create(**kwargs)
        except Exception as exc:  # noqa: BLE001 - SDK errors are version-specific and must be sanitized.
            raise safe_provider_error(exc, self.provider_id, self.model_id) from None
        text = "".join(
            block.text for block in response.content if getattr(block, "type", None) == "text"
        )
        usage = getattr(response, "usage", None)
        normalized = usage_from_counts(
            getattr(usage, "input_tokens", None), getattr(usage, "output_tokens", None)
        )
        return ChatResponse(
            text,
            self.provider_id,
            str(getattr(response, "model", self.model_id)),
            getattr(response, "stop_reason", None),
            normalized,
        )

    async def stream(self, request: ChatRequest) -> AsyncIterator[StreamEvent]:
        sequence = 0
        if self.async_client is None:
            yield StreamEvent(
                "error",
                1,
                error=ProviderError(
                    ErrorCategory.CONFIGURATION,
                    "Anthropic async client is unavailable.",
                    provider_id=self.provider_id,
                    model_id=self.model_id,
                ),
            )
            return
        system, messages = _messages(request)
        kwargs = {
            "model": self.model_id,
            "messages": messages,
            "max_tokens": request.max_output_tokens or 1024,
        }
        if system:
            kwargs["system"] = system
        if request.temperature is not None:
            kwargs["temperature"] = request.temperature
        if request.stop:
            kwargs["stop_sequences"] = list(request.stop)
        try:
            async with self.async_client.messages.stream(**kwargs) as stream:
                async for text in stream.text_stream:
                    if text:
                        sequence += 1
                        yield StreamEvent("text", sequence, text=text)
                response = await stream.get_final_message()
            usage = usage_from_counts(response.usage.input_tokens, response.usage.output_tokens)
            sequence += 1
            yield StreamEvent(
                "complete",
                sequence,
                response=ChatResponse(
                    "", self.provider_id, self.model_id, response.stop_reason, usage
                ),
            )
        except Exception as exc:  # noqa: BLE001 - SDK errors are version-specific and must be sanitized.
            sequence += 1
            yield StreamEvent(
                "error", sequence, error=safe_provider_error(exc, self.provider_id, self.model_id)
            )
