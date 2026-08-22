"""
Conditional edge functions — the routing logic that reads state and returns
the name of the next node. One function per branching point in the graph:

- route_after_router(state)             -> "rewriter" | "direct_answer" | "clarify"
- route_after_relevance_grade(state)    -> "generator" | "web_fallback" | "rewriter"
- route_after_hallucination_check(state)-> "answer_grader" | "rewriter" (if retries left)
- route_after_answer_grade(state)       -> "citation_formatter" | "rewriter" (if retries left)

Every loop-back edge MUST check state["retry_count"] against
config["max_self_correction_retries"] to guarantee termination.
"""


def route_after_router(state: dict) -> str:
    raise NotImplementedError


def route_after_relevance_grade(state: dict) -> str:
    raise NotImplementedError


def route_after_hallucination_check(state: dict) -> str:
    raise NotImplementedError


def route_after_answer_grade(state: dict) -> str:
    raise NotImplementedError
