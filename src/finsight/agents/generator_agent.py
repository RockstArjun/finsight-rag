"""
Synthesis agent. Generates the answer strictly from the provided context
chunks, with inline citation markers (e.g. [1], [2]) tied to chunk metadata.

Has tool access (LangChain tool-calling via Ollama's function-calling
support) to finsight.tools.financial_calculator for any question requiring
arithmetic on retrieved figures (growth %, margin %, ratios) — numbers must
be computed, never estimated by the LLM directly.
"""

from finsight.agents.base import BaseAgent


class GeneratorAgent(BaseAgent):
    def run(self, state: dict) -> dict:
        raise NotImplementedError
