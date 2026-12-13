import logging

import pytest

from finsight.llm.config import GatewayConfig, ProviderConfig
from finsight.llm.gateway import ChatGateway
from finsight.llm.types import ChatMessage, ChatRequest, ErrorCategory, ProviderError


class FailingProvider:
    provider_id = "ollama"
    model_id = "model"

    def complete(self, request):
        raise RuntimeError("private prompt canary and API key canary")


@pytest.mark.parametrize("level", [logging.WARNING, logging.INFO])
def test_gateway_logs_and_errors_do_not_include_prompt_or_raw_exception(caplog, level):
    gateway = ChatGateway(
        GatewayConfig("ollama", {"ollama": ProviderConfig("ollama", "model")}),
        {"ollama": FailingProvider()},
    )
    with caplog.at_level(level), pytest.raises(ProviderError) as error:
        gateway.complete(ChatRequest((ChatMessage("user", "private prompt canary"),)))
    output = caplog.text + str(error.value)
    assert "canary" not in output
    assert error.value.category == ErrorCategory.INTERNAL
