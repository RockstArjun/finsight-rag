"""Deterministic extraction for the supported SEC filing demo universe."""

from __future__ import annotations

import re

COMPANY_TO_TICKER = {
    "apple": "AAPL",
    "microsoft": "MSFT",
    "google": "GOOGL",
    "alphabet": "GOOGL",
    "amazon": "AMZN",
    "nvidia": "NVDA",
    "meta": "META",
    "facebook": "META",
    "jpmorgan": "JPM",
    "jp morgan": "JPM",
    "tesla": "TSLA",
}
KNOWN_TICKERS = set(COMPANY_TO_TICKER.values())
_FORM_PATTERN = re.compile(r"\b(10\s*[- ]?\s*[KQ]|8\s*[- ]?\s*K)\b", re.IGNORECASE)
_YEAR_PATTERN = re.compile(r"\b(?:FY\s*)?(20\d{2})\b", re.IGNORECASE)
_FISCAL_CONTEXT = re.compile(r"\b(?:fiscal\s+years?|FY)(?=\s|20\d{2}|\b)", re.IGNORECASE)
_QUARTER_PATTERN = re.compile(r"\b(?:fiscal\s+)?(?:Q([1-4])|quarter\s+([1-4]))\b", re.IGNORECASE)


def extract_tickers(query: str) -> list[str]:
    query_lower = query.lower()
    found = set()
    for name, ticker in COMPANY_TO_TICKER.items():
        if re.search(rf"\b{re.escape(name)}\b", query_lower):
            found.add(ticker)
    for ticker in KNOWN_TICKERS:
        if re.search(rf"\b{ticker}\b", query, re.IGNORECASE):
            found.add(ticker)
    return sorted(found)


def extract_query_entities(query: str) -> dict:
    """Extract known company, SEC form, and fiscal period constraints."""
    tickers = extract_tickers(query)
    forms = []
    for match in _FORM_PATTERN.finditer(query):
        form = re.sub(r"\s+", "", match.group(1)).replace("-", "-").upper()
        form = form.replace("10K", "10-K").replace("10Q", "10-Q").replace("8K", "8-K")
        if form not in forms:
            forms.append(form)

    fiscal_years = []
    if _FISCAL_CONTEXT.search(query) or _QUARTER_PATTERN.search(query):
        fiscal_years = sorted({match.group(1) for match in _YEAR_PATTERN.finditer(query)})

    fiscal_periods = sorted(
        {f"Q{match.group(1) or match.group(2)}" for match in _QUARTER_PATTERN.finditer(query)}
    )
    if re.search(r"\bFY\s*20\d{2}\b|\b(?:full|fiscal)\s+year\b", query, re.IGNORECASE):
        fiscal_periods.append("FY")

    entities: dict[str, list[str] | str] = {}
    if tickers:
        entities["ticker"] = tickers
    if forms:
        entities["doc_type"] = forms
    if fiscal_years:
        entities["fiscal_year"] = fiscal_years
    if fiscal_periods:
        entities["fiscal_period"] = sorted(set(fiscal_periods))
    return entities


def decompose_query(query: str, entities: dict | None = None) -> list[dict]:
    """Expand supported multi-entity/period comparisons into scoped searches."""
    entities = entities or extract_query_entities(query)
    tickers = entities.get("ticker", [])
    years = entities.get("fiscal_year", [])
    tickers = tickers if isinstance(tickers, list) else [tickers]
    years = years if isinstance(years, list) else [years]
    if len(tickers) <= 1 and len(years) <= 1:
        return [{"query": query, "filters": entities}]

    ticker_values = tickers or [None]
    year_values = years or [None]
    subqueries = []
    for ticker in ticker_values:
        for year in year_values:
            filters = {key: value for key, value in entities.items() if key not in {"ticker", "fiscal_year"}}
            if ticker:
                filters["ticker"] = ticker
            if year:
                filters["fiscal_year"] = year
            subqueries.append({"query": query, "filters": filters})
    return subqueries
