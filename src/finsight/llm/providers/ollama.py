"""Ollama adapter using the repository's existing LangChain integration."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_ollama import ChatOllama

from finsight.llm.config import ProviderConfig
from finsight.llm.providers.base import safe_provider_error
from finsight.llm.types import (
    ChatMessage,
    ChatRequest,
    ChatResponse,
    ProviderError,
    StreamEvent,
    usage_from_counts,
)


def _messages(messages: tuple[ChatMessage, ...]) -> list[Any]:
    classes = {
        "system": SystemMessage,
        "user": HumanMessage,
        "assistant": AIMessage,
        "tool": HumanMessage,
    }
    return [classes[item.role](content=item.content) for item in messages]


class OllamaProvider:
    provider_id = "ollama"

    def __init__(self, config: ProviderConfig, client: Any | None = None) -> None:
        self.config = config
        self.model_id = config.model_id
        self.client = client or ChatOllama(
            model=config.model_id,
            base_url=config.base_url or "http://localhost:11434",
            temperature=0,
            sync_client_kwargs={"timeout": config.timeout_seconds},
            async_client_kwargs={"timeout": config.timeout_seconds},
        )

    def complete(self, request: ChatRequest) -> ChatResponse:
        options: dict[str, Any] = {}
        if request.temperature is not None:
            options["temperature"] = request.temperature
        if request.max_output_tokens is not None:
            options["num_predict"] = request.max_output_tokens
        if request.stop:
            options["stop"] = list(request.stop)
        try:
            result = self.client.invoke(
                _messages(request.messages),
                think=False,
                **({"options": options} if options else {}),
            )
        except ProviderError:
            raise
        except Exception as exc:  # noqa: BLE001 - SDK errors are version-specific and must be sanitized.
            raise safe_provider_error(exc, self.provider_id, self.model_id) from None
        metadata = getattr(result, "response_metadata", {}) or {}
        token_usage = getattr(result, "usage_metadata", {}) or {}
        usage = usage_from_counts(token_usage.get("input_tokens"), token_usage.get("output_tokens"))
        return ChatResponse(
            content=str(result.content),
            provider_id=self.provider_id,
            model_id=str(metadata.get("model", self.model_id)),
            finish_reason=metadata.get("done_reason"),
            usage=usage,
            raw_metadata={
                "load_duration": metadata.get("load_duration"),
                "total_duration": metadata.get("total_duration"),
            },
        )

    async def stream(self, request: ChatRequest) -> AsyncIterator[StreamEvent]:
        sequence = 0
        options: dict[str, Any] = {}
        if request.temperature is not None:
            options["temperature"] = request.temperature
        if request.max_output_tokens is not None:
            options["num_predict"] = request.max_output_tokens
        if request.stop:
            options["stop"] = list(request.stop)
        try:
            # Thinking-capable Ollama models may emit reasoning-only chunks for
            # a long time without user-visible content. Keep chat responses on
            # the final-answer channel; the gateway does not expose reasoning.
            kwargs = {"think": False}
            if options:
                kwargs["options"] = options
            async for chunk in self.client.astream(_messages(request.messages), **kwargs):
                text = str(getattr(chunk, "content", "") or "")
                if text:
                    sequence += 1
                    yield StreamEvent("text", sequence, text=text)
            sequence += 1
            yield StreamEvent(
                "complete", sequence, response=ChatResponse("", self.provider_id, self.model_id)
            )
        except Exception as exc:  # noqa: BLE001 - SDK errors are version-specific and must be sanitized.
            err = (
                exc
                if isinstance(exc, ProviderError)
                else safe_provider_error(exc, self.provider_id, self.model_id)
            )
            sequence += 1
            yield StreamEvent("error", sequence, error=err)
