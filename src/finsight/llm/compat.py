"""Small LangChain-compatible wrapper for gradual migration of current callers."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import AIMessage, BaseMessage

from finsight.llm.gateway import ChatGateway, get_gateway
from finsight.llm.types import ChatMessage, ChatRequest


def _message(item: Any) -> ChatMessage:
    if isinstance(item, ChatMessage):
        return item
    if isinstance(item, BaseMessage):
        role = {"system": "system", "human": "user", "ai": "assistant"}.get(item.type, "user")
        return ChatMessage(role=role, content=str(item.content))
    if isinstance(item, dict):
        return ChatMessage(role=item.get("role", "user"), content=str(item.get("content", "")))
    raise TypeError(f"Unsupported chat message type: {type(item).__name__}")


class GatewayChatModel:
    """Provides the `invoke` shape used by current LangChain-based scripts."""

    def __init__(
        self,
        gateway: ChatGateway | None = None,
        *,
        provider_id: str | None = None,
        temperature: float = 0,
    ) -> None:
        self.gateway = gateway or get_gateway()
        self.provider_id = provider_id
        self.temperature = temperature

    def invoke(self, input: Any, config: Any = None, **kwargs: Any) -> AIMessage:
        if isinstance(input, str):
            messages = (ChatMessage("user", input),)
        else:
            messages = tuple(_message(item) for item in input)
        response = self.gateway.complete(
            ChatRequest(
                messages=messages,
                temperature=kwargs.pop("temperature", self.temperature),
                max_output_tokens=kwargs.pop("max_tokens", None),
                stop=tuple(kwargs.pop("stop", ()) or ()),
            ),
            provider_id=self.provider_id,
        )
        usage = {}
        if response.usage.input_tokens is not None and response.usage.output_tokens is not None:
            usage = {
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
                "total_tokens": response.usage.total_tokens or 0,
            }
        return AIMessage(
            content=response.content,
            response_metadata={
                "provider": response.provider_id,
                "model": response.model_id,
                "finish_reason": response.finish_reason,
                "cost": str(response.cost.amount) if response.cost.amount is not None else None,
            },
            usage_metadata=usage if usage else None,
        )


def create_chat_model(
    *, provider_id: str | None = None, temperature: float = 0
) -> GatewayChatModel:
    return GatewayChatModel(provider_id=provider_id, temperature=temperature)
