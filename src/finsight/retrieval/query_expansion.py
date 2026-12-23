"""Deterministic financial domain synonym expansion for sparse retrieval."""

from __future__ import annotations

import re

_EXPANSION_RULES: tuple[tuple[re.Pattern[str], tuple[str, ...]], ...] = (
    (re.compile(r"\br\s*&\s*d\b", re.IGNORECASE), ("research and development", "operating expenses")),
    (
        re.compile(r"\bresearch\s+and\s+development\b", re.IGNORECASE),
        ("r&d", "operating expenses"),
    ),
    (re.compile(r"\brevenue\b", re.IGNORECASE), ("net sales", "total revenue")),
    (re.compile(r"\bnet\s+sales\b", re.IGNORECASE), ("total revenue", "revenue")),
    (
        re.compile(r"\bgross\s+margin\b", re.IGNORECASE),
        ("gross margin percentage", "cost of sales"),
    ),
    (
        re.compile(r"\boperating\s+income\b", re.IGNORECASE),
        ("operating income loss", "operating margin"),
    ),
    (re.compile(r"\bcapex\b", re.IGNORECASE), ("capital expenditures", "property and equipment")),
    (
        re.compile(r"\bsupply\s+chain\b", re.IGNORECASE),
        ("manufacturing", "outsourcing", "suppliers"),
    ),
    (
        re.compile(r"\blegal\s+proceedings\b", re.IGNORECASE),
        ("litigation", "antitrust", "claims"),
    ),
    (re.compile(r"\bservices\b", re.IGNORECASE), ("services net sales", "recurring revenue")),
)


def expand_financial_query(query: str) -> str:
    """Append high-signal SEC table/prose synonyms for BM25 without duplicating existing terms."""
    base = (query or "").strip()
    if not base:
        return ""
    lowered = base.lower()
    additions: list[str] = []
    seen: set[str] = set()
    for pattern, synonyms in _EXPANSION_RULES:
        if not pattern.search(base):
            continue
        for synonym in synonyms:
            key = synonym.lower()
            if key not in lowered and key not in seen:
                seen.add(key)
                additions.append(synonym)
    if not additions:
        return base
    return f"{base} {' '.join(additions)}"
