"""
Lightweight ticker detection from a query string — a rule-based preview of
what the query rewriter agent (Phase 4) will eventually do with an LLM.
"""
import re

COMPANY_TO_TICKER = {
    "apple": "AAPL", "microsoft": "MSFT", "google": "GOOGL", "alphabet": "GOOGL",
    "amazon": "AMZN", "nvidia": "NVDA", "meta": "META", "facebook": "META",
    "jpmorgan": "JPM", "jp morgan": "JPM", "tesla": "TSLA",
}
KNOWN_TICKERS = set(COMPANY_TO_TICKER.values())


def extract_tickers(query: str) -> list[str]:
    query_lower = query.lower()
    found = set()

    for name, ticker in COMPANY_TO_TICKER.items():
        if name in query_lower:
            found.add(ticker)

    for ticker in KNOWN_TICKERS:
        if re.search(rf"\b{ticker}\b", query):
            found.add(ticker)

    return sorted(found)
