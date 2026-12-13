"""Google Gemini adapter using the optional google-genai SDK."""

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


def _contents(request: ChatRequest) -> list[dict[str, Any]]:
    return [
        {"role": "model" if item.role == "assistant" else "user", "parts": [{"text": item.content}]}
        for item in request.messages
        if item.role != "system"
    ]


def _generation_config(request: ChatRequest) -> dict[str, Any]:
    config: dict[str, Any] = {}
    system = "\n\n".join(item.content for item in request.messages if item.role == "system")
    if system:
        config["system_instruction"] = system
    if request.temperature is not None:
        config["temperature"] = request.temperature
    if request.max_output_tokens is not None:
        config["max_output_tokens"] = request.max_output_tokens
    if request.stop:
        config["stop_sequences"] = list(request.stop)
    return config


class GeminiProvider:
    provider_id = "gemini"

    def __init__(
        self, config: ProviderConfig, client: Any | None = None, async_client: Any | None = None
    ) -> None:
        import os

        self.config = config
        self.model_id = config.model_id
        key = os.getenv(config.credential_env or "GOOGLE_API_KEY")
        if client is None:
            if not key:
                raise ProviderError(
                    ErrorCategory.CONFIGURATION,
                    f"Set {config.credential_env or 'GOOGLE_API_KEY'} to use Gemini.",
                    provider_id=self.provider_id,
                    model_id=self.model_id,
                )
            try:
                from google import genai
            except ImportError:
                raise ProviderError(
                    ErrorCategory.CONFIGURATION,
                    "Install the Gemini extra: pip install -e '.[gemini]'.",
                    provider_id=self.provider_id,
                    model_id=self.model_id,
                ) from None
            client = genai.Client(
                api_key=key, http_options={"timeout": int(config.timeout_seconds * 1000)}
            )
        self.client = client
        if async_client is None:
            async_client = getattr(client, "aio", None)
        self.async_client = async_client

    def complete(self, request: ChatRequest) -> ChatResponse:
        config = _generation_config(request)
        try:
            response = self.client.models.generate_content(
                model=self.model_id, contents=_contents(request), config=config or None
            )
        except Exception as exc:  # noqa: BLE001 - SDK errors are version-specific and must be sanitized.
            raise safe_provider_error(exc, self.provider_id, self.model_id) from None
        usage = getattr(response, "usage_metadata", None)
        normalized = usage_from_counts(
            getattr(usage, "prompt_token_count", None),
            getattr(usage, "candidates_token_count", None),
        )
        finish = None
        candidates = getattr(response, "candidates", None) or []
        if candidates:
            finish = str(getattr(candidates[0], "finish_reason", "") or "") or None
        return ChatResponse(
            str(getattr(response, "text", "") or ""),
            self.provider_id,
            self.model_id,
            finish,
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
                    "Gemini async client is unavailable.",
                    provider_id=self.provider_id,
                    model_id=self.model_id,
                ),
            )
            return
        config = _generation_config(request)
        try:
            stream = await self.async_client.models.generate_content_stream(
                model=self.model_id, contents=_contents(request), config=config or None
            )
            usage = None
            finish = None
            async for part in stream:
                text = str(getattr(part, "text", "") or "")
                if text:
                    sequence += 1
                    yield StreamEvent("text", sequence, text=text)
                metadata = getattr(part, "usage_metadata", None)
                if metadata:
                    usage = usage_from_counts(
                        getattr(metadata, "prompt_token_count", None),
                        getattr(metadata, "candidates_token_count", None),
                    )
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
