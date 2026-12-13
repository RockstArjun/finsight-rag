"""OpenAI chat adapter; imports the optional official SDK only when selected."""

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


class OpenAIProvider:
    provider_id = "openai"

    def __init__(
        self, config: ProviderConfig, client: Any | None = None, async_client: Any | None = None
    ) -> None:
        self.config = config
        self.model_id = config.model_id
        if client is None:
            key = __import__("os").getenv(config.credential_env or "OPENAI_API_KEY")
            if not key:
                raise ProviderError(
                    ErrorCategory.CONFIGURATION,
                    f"Set {config.credential_env or 'OPENAI_API_KEY'} to use OpenAI.",
                    provider_id=self.provider_id,
                    model_id=self.model_id,
                )
            try:
                from openai import OpenAI
            except ImportError:
                raise ProviderError(
                    ErrorCategory.CONFIGURATION,
                    "Install the OpenAI extra: pip install -e '.[openai]'.",
                    provider_id=self.provider_id,
                    model_id=self.model_id,
                ) from None
            client = OpenAI(api_key=key, timeout=config.timeout_seconds)
        self.client = client
        if (
            async_client is None
            and client is not None
            and type(client).__module__.startswith("openai")
        ):
            try:
                from openai import AsyncOpenAI

                async_client = AsyncOpenAI(
                    api_key=__import__("os").getenv(config.credential_env or "OPENAI_API_KEY"),
                    timeout=config.timeout_seconds,
                )
            except Exception:  # noqa: BLE001 - Async client is optional; sync generation remains available.
                async_client = None
        self.async_client = async_client

    def complete(self, request: ChatRequest) -> ChatResponse:
        kwargs = {
            "model": self.model_id,
            "messages": [{"role": m.role, "content": m.content} for m in request.messages],
        }
        if request.temperature is not None:
            kwargs["temperature"] = request.temperature
        if request.max_output_tokens is not None:
            kwargs["max_tokens"] = request.max_output_tokens
        if request.stop:
            kwargs["stop"] = list(request.stop)
        try:
            response = self.client.chat.completions.create(**kwargs)
        except Exception as exc:  # noqa: BLE001 - SDK errors are version-specific and must be sanitized.
            raise safe_provider_error(exc, self.provider_id, self.model_id) from None
        choice = response.choices[0]
        usage = getattr(response, "usage", None)
        normalized = usage_from_counts(
            getattr(usage, "prompt_tokens", None), getattr(usage, "completion_tokens", None)
        )
        return ChatResponse(
            str(choice.message.content or ""),
            self.provider_id,
            str(getattr(response, "model", self.model_id)),
            getattr(choice, "finish_reason", None),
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
                    "OpenAI async client is unavailable.",
                    provider_id=self.provider_id,
                    model_id=self.model_id,
                ),
            )
            return
        kwargs = {
            "model": self.model_id,
            "messages": [{"role": m.role, "content": m.content} for m in request.messages],
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if request.temperature is not None:
            kwargs["temperature"] = request.temperature
        if request.max_output_tokens is not None:
            kwargs["max_tokens"] = request.max_output_tokens
        if request.stop:
            kwargs["stop"] = list(request.stop)
        try:
            stream = await self.async_client.chat.completions.create(**kwargs)
            usage = None
            finish = None
            async for part in stream:
                if getattr(part, "usage", None):
                    usage = usage_from_counts(
                        part.usage.prompt_tokens, part.usage.completion_tokens
                    )
                for choice in getattr(part, "choices", []) or []:
                    if choice.delta.content:
                        sequence += 1
                        yield StreamEvent("text", sequence, text=choice.delta.content)
                    if choice.finish_reason:
                        finish = choice.finish_reason
            sequence += 1
            yield StreamEvent(
                "complete",
                sequence,
                response=ChatResponse(
                    "",
                    self.provider_id,
                    self.model_id,
                    finish,
                    usage or usage_from_counts(None, None),
                ),
            )
        except Exception as exc:  # noqa: BLE001 - SDK errors are version-specific and must be sanitized.
            sequence += 1
            yield StreamEvent(
                "error", sequence, error=safe_provider_error(exc, self.provider_id, self.model_id)
            )
