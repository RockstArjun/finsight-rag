"""
Lightweight operational metrics independent of RAGAS: per-query latency
breakdown by node, retry-loop trigger rate, web-fallback trigger rate,
citation count per answer. Logged via structlog for local observability
(swap for LangSmith/Phoenix if you want a hosted trace UI).
"""


def record_query_metrics(state: dict, latencies: dict) -> None:
    raise NotImplementedError
