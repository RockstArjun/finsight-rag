"""
Self-RAG groundedness check. Verifies every factual claim and number in the
draft generation is directly supported by the retrieved context chunks
(not the LLM's parametric knowledge). Binary-ish output: grounded /
not_grounded, plus the specific unsupported claim(s) if not_grounded — that
feedback is what gets passed back into the rewriter/generator on retry.
"""

from finsight.agents.base import BaseAgent


class HallucinationGraderAgent(BaseAgent):
    def run(self, state: dict) -> dict:
        raise NotImplementedError
