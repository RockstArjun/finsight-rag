from langchain_core.messages import HumanMessage, SystemMessage

from finsight.llm.compat import GatewayChatModel
from finsight.llm.types import ChatResponse, Usage


class FakeGateway:
    def complete(self, request, provider_id=None):
        assert [item.role for item in request.messages] == ["system", "user"]
        return ChatResponse("supported answer", "ollama", "model", "stop", Usage(2, 4))


def test_langchain_compatibility_preserves_invoke_result_shape():
    result = GatewayChatModel(FakeGateway(), temperature=0).invoke(
        [SystemMessage(content="rules"), HumanMessage(content="question")]
    )
    assert result.content == "supported answer"
    assert result.response_metadata["provider"] == "ollama"
    assert result.usage_metadata["total_tokens"] == 6
