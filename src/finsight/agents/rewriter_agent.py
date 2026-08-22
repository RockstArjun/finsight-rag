"""
Query Analysis & Rewriter agent. Two jobs:

1. Contextualize: resolve pronouns/follow-ups against chat history
   ("how did it change?" -> "how did Apple's gross margin change between
   fiscal 2023 and fiscal 2024?").
2. Decompose: for multi-hop / comparative questions, split into independent
   sub-queries (e.g. "compare R&D spend of AAPL and MSFT over 3 years" ->
   ["AAPL R&D spend FY2022-2024", "MSFT R&D spend FY2022-2024"]), each
   carrying its own resolved entity filters (ticker, fiscal_year, doc_type).

This agent is also the re-entry point for the self-correction loop: if the
hallucination/answer grader rejects a generation, control returns here with
state["retry_count"] incremented and feedback appended to the prompt.
"""

from finsight.agents.base import BaseAgent


class RewriterAgent(BaseAgent):
    def run(self, state: dict) -> dict:
        raise NotImplementedError
