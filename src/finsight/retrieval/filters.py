"""Normalize query constraints once for both dense and sparse retrieval."""

from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import date

_ALIASES = {
    "ticker": ("ticker", "tickers"),
    "doc_type": ("doc_type", "form", "forms"),
    "fiscal_year": ("fiscal_year", "fiscal_years", "year", "years"),
    "fiscal_period": ("fiscal_period", "fiscal_periods", "quarter", "period"),
    "section": ("section", "sections"),
    "filing_date": ("filing_date", "filing_date_range"),
    "cik": ("cik",),
}


def _first_present(values: Mapping, names: tuple[str, ...]):
    for name in names:
        if name in values:
            return values[name]
    return None


def _normalize_values(value, transform=lambda item: item):
    if value is None or value == "":
        return None
    if isinstance(value, (list, tuple, set)):
        normalized = sorted({transform(item) for item in value if item is not None and item != ""})
        return normalized or None
    return transform(value)


def _normalize_date_range(value):
    if value is None:
        return None
    if not isinstance(value, Mapping) or not value or set(value) - {"gt", "gte", "lt", "lte"}:
        raise ValueError("filing_date must contain one or more of gt, gte, lt, lte")
    normalized = {}
    for bound, raw in value.items():
        try:
            normalized[bound] = date.fromisoformat(str(raw)).isoformat()
        except (TypeError, ValueError) as exc:
            raise ValueError(f"filing_date {bound} must be an ISO date") from exc
    if normalized.get("gt") and normalized.get("gte"):
        raise ValueError("filing_date cannot specify both gt and gte")
    if normalized.get("lt") and normalized.get("lte"):
        raise ValueError("filing_date cannot specify both lt and lte")
    low = normalized.get("gte", normalized.get("gt"))
    high = normalized.get("lte", normalized.get("lt"))
    if low and high and low > high:
        raise ValueError("filing_date lower bound must not exceed upper bound")
    return normalized


def _normalize_year(value):
    if isinstance(value, Mapping):
        if not value or set(value) - {"gt", "gte", "lt", "lte"}:
            raise ValueError("fiscal_year range must contain gt, gte, lt, or lte")
        try:
            return {key: int(year) for key, year in value.items()}
        except (TypeError, ValueError) as exc:
            raise ValueError("fiscal_year values must be four-digit years") from exc
    return _normalize_values(value, lambda item: int(item))


def build_filters(parsed_entities: dict | None) -> dict:
    """Return canonical filter values shared by Qdrant and BM25.

    Unknown or unresolved entity mentions fail closed rather than silently
    allowing an unfiltered search.
    """
    entities = parsed_entities or {}
    unresolved = entities.get("unresolved_entities") or entities.get("unknown_entities")
    if unresolved:
        raise ValueError(f"unresolved entity filter(s): {', '.join(map(str, unresolved))}")

    filters = {}
    normalizers = {
        "ticker": lambda value: str(value).strip().upper(),
        "doc_type": lambda value: str(value).strip().upper(),
        "fiscal_period": lambda value: str(value).strip().upper(),
        "section": lambda value: str(value).strip(),
        "cik": lambda value: str(value).strip().lstrip("0") or "0",
    }
    for field, aliases in _ALIASES.items():
        value = _first_present(entities, aliases)
        if value is None:
            continue
        if field == "filing_date":
            normalized = _normalize_date_range(value)
        elif field == "fiscal_year":
            normalized = _normalize_year(value)
        else:
            normalized = _normalize_values(value, normalizers[field])
        if normalized is not None:
            filters[field] = normalized
    return filters


RESERVED_TENANT_KEYS = frozenset({"tenant_id", "visibility", "document_id", "org_id"})


def strip_reserved_filters(filters: Mapping | None) -> dict:
    """Drop server-controlled tenant/visibility keys supplied by untrusted clients."""
    if not filters:
        return {}
    return {
        key: value
        for key, value in filters.items()
        if str(key) not in RESERVED_TENANT_KEYS
    }


def visibility_matches(metadata: Mapping, tenant_id: str | None) -> bool:
    """Return True iff metadata belongs to the shared public corpus or the caller's tenant."""
    meta_tenant = metadata.get("tenant_id")
    if meta_tenant is None or str(meta_tenant).strip() == "":
        return True
    if not tenant_id:
        return False
    return str(meta_tenant) == str(tenant_id)


_ITEM_CODE_RE = re.compile(r"\bitem\s+(\d+[a-z]?)\b", re.IGNORECASE)


def normalize_section_key(raw: str | None) -> str:
    """Normalize punctuation, quotes, dashes, case, and trailing whitespace in SEC section titles."""
    if not raw:
        return ""
    text = (
        str(raw)
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u2032", "'")
        .replace("`", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2013", "-")
        .replace("\u2014", "-")
    )
    text = " ".join(text.strip().lower().split())
    return text.rstrip(" .,:;-")


def extract_sec_item_code(raw: str | None) -> str | None:
    """Extract canonical SEC filing Item identifier (e.g. 'item 7', 'item 1a') when present."""
    normalized = normalize_section_key(raw)
    if not normalized:
        return None
    match = _ITEM_CODE_RE.search(normalized)
    if not match:
        return None
    return f"item {match.group(1).lower()}"


def section_matches(actual: str | None, expected: str | list[str] | tuple[str, ...] | set[str]) -> bool:
    """Match SEC section strings across apostrophe variants, truncated headings, and Item codes."""
    if isinstance(expected, (list, tuple, set)):
        return any(section_matches(actual, item) for item in expected)
    act_norm = normalize_section_key(actual)
    exp_norm = normalize_section_key(str(expected) if expected is not None else "")
    if not exp_norm:
        return True
    if not act_norm:
        return False
    if act_norm == exp_norm or act_norm.startswith(exp_norm) or exp_norm.startswith(act_norm):
        return True
    act_item = extract_sec_item_code(act_norm)
    exp_item = extract_sec_item_code(exp_norm)
    return bool(act_item and exp_item and act_item == exp_item)


def metadata_matches(metadata: Mapping, filters: Mapping) -> bool:
    """Apply normalized scalar/list/range filters to a sparse result payload."""
    clean_filters = strip_reserved_filters(filters)
    for field, expected in clean_filters.items():
        actual = metadata.get(field)
        if field == "section":
            if not section_matches(None if actual is None else str(actual), expected):
                return False
            continue
        if isinstance(expected, list):
            if actual not in expected:
                return False
        elif isinstance(expected, Mapping):
            if actual is None:
                return False
            actual_text = str(actual)
            for bound, value in expected.items():
                if bound in ("gt", "gte"):
                    if actual_text < value or (bound == "gt" and actual_text == value):
                        return False
                elif actual_text > value or (bound == "lt" and actual_text == value):
                    return False
        elif str(actual) != str(expected):
            return False
    return True
