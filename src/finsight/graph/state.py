"""
LangGraph state schema for the FinSight pipeline. This TypedDict is the
single contract every node reads from / writes to — keep it the source of
truth when adding a new agent.
"""

from typing import TypedDict


class FinSightState(TypedDict, total=False):
    messages: list                 # full chat history (LangChain BaseMessage list)
    original_query: str
    route: str                     # "retrieve" | "direct" | "clarify"
    sub_queries: list[dict]        # decomposed queries + resolved entity filters
    retrieved_chunks: list[dict]
    reranked_chunks: list[dict]
    relevance_grade: str           # "relevant" | "irrelevant" | "ambiguous"
    used_web_fallback: bool
    draft_answer: str
    hallucination_grade: str       # "grounded" | "not_grounded"
    answer_grade: str              # "addresses_question" | "off_target"
    retry_count: int
    final_answer: str
    citations: list[dict]
    low_confidence: bool
