import pytest

from finsight.retrieval.filters import build_filters


def test_build_filters_normalizes_entities_and_periods():
    assert build_filters(
        {
            "tickers": ["aapl", "MSFT"],
            "forms": "10-k",
            "fiscal_year": [2023, 2024],
            "fiscal_period": "fy",
            "section": "Item 1A - Risk Factors",
        }
    ) == {
        "ticker": ["AAPL", "MSFT"],
        "doc_type": "10-K",
        "fiscal_year": [2023, 2024],
        "fiscal_period": "FY",
        "section": "Item 1A - Risk Factors",
    }


def test_build_filters_supports_filing_date_ranges_and_removes_empty_values():
    assert build_filters(
        {"filing_date": {"gte": "2024-01-01", "lte": "2024-12-31"}, "ticker": ""}
    ) == {"filing_date": {"gte": "2024-01-01", "lte": "2024-12-31"}}


def test_build_filters_rejects_unknown_requested_entity_instead_of_dropping_scope():
    with pytest.raises(ValueError, match="unresolved"):
        build_filters({"unresolved_entities": ["Acme Widgets"]})


def test_build_filters_rejects_malformed_date_range():
    with pytest.raises(ValueError, match="filing_date"):
        build_filters({"filing_date": {"after": "2024-01-01"}})
