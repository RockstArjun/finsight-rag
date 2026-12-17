"""Normalize query constraints once for both dense and sparse retrieval."""

from __future__ import annotations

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


def metadata_matches(metadata: Mapping, filters: Mapping) -> bool:
    """Apply normalized scalar/list/range filters to a sparse result payload."""
    clean_filters = strip_reserved_filters(filters)
    for field, expected in clean_filters.items():
        actual = metadata.get(field)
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
