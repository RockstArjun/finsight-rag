"""
Corrective RAG (CRAG) relevance grader. For each reranked chunk, scores
relevance to the (sub-)query as relevant / ambiguous / irrelevant.

Routing decision built on this agent's output:
  - majority relevant      -> proceed to generation
  - majority irrelevant    -> route to web_search_fallback tool node
  - ambiguous / mixed      -> route back to rewriter for one query refinement
                              before falling back to web search
"""

from finsight.agents.base import BaseAgent


class RelevanceGraderAgent(BaseAgent):
    def run(self, state: dict) -> dict:
        raise NotImplementedError
