"""
Classifies query intent and decides the graph route:
  - "retrieve"   -> needs filing/transcript knowledge, go to query analysis
  - "direct"     -> answerable from chat history alone (follow-up clarification)
  - "clarify"    -> too ambiguous (e.g. no ticker given, "compare them" with
                    no prior context) -> ask the user a clarifying question
This is the Adaptive RAG decision point: not every query needs retrieval.
"""

from finsight.agents.base import BaseAgent


class RouterAgent(BaseAgent):
    def run(self, state: dict) -> dict:
        raise NotImplementedError
