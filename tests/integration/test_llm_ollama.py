"""Optional live Ollama smoke test; enable with FINSIGHT_OLLAMA_SMOKE=1."""

import os

import pytest

from finsight.llm.config import GatewayConfig, ProviderConfig
from finsight.llm.gateway import ChatGateway
from finsight.llm.types import ChatMessage, ChatRequest

pytestmark = pytest.mark.skipif(
    os.getenv("FINSIGHT_OLLAMA_SMOKE") != "1",
    reason="set FINSIGHT_OLLAMA_SMOKE=1 to call local Ollama",
)


def test_live_ollama_chat_completion():
    model = os.getenv("GENERATION_MODEL", "gemma4:12b-mlx")
    provider = ProviderConfig(
        "ollama",
        model,
        base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        timeout_seconds=60,
    )
    gateway = ChatGateway(GatewayConfig("ollama", {"ollama": provider}))
    result = gateway.complete(
        ChatRequest((ChatMessage("user", "Reply with a short greeting."),), max_output_tokens=128)
    )
    assert result.content.strip()
