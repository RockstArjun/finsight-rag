from finsight.retrieval.entity_extraction import (
    decompose_query,
    extract_query_entities,
    extract_tickers,
)


def test_extract_tickers_has_word_boundaries_and_supports_aliases():
    assert extract_tickers("Compare Apple, Microsoft, and JPMorgan.") == ["AAPL", "JPM", "MSFT"]
    assert extract_tickers("AAPLAPPLE is not a ticker match") == []


def test_extract_query_entities_finds_forms_years_and_quarters():
    assert extract_query_entities("Compare Apple's 10-K FY2024 and FY2023 filings") == {
        "ticker": ["AAPL"],
        "doc_type": ["10-K"],
        "fiscal_year": ["2023", "2024"],
        "fiscal_period": ["FY"],
    }
    assert extract_query_entities("MSFT 10-Q fiscal Q2 2025") == {
        "ticker": ["MSFT"],
        "doc_type": ["10-Q"],
        "fiscal_year": ["2025"],
        "fiscal_period": ["Q2"],
    }


def test_decompose_query_preserves_all_entity_period_combinations():
    query = "Compare Apple and Microsoft in fiscal years 2023 and 2024"
    result = decompose_query(query)

    assert len(result) == 4
    assert {(item["filters"]["ticker"], item["filters"]["fiscal_year"]) for item in result} == {
        ("AAPL", "2023"),
        ("AAPL", "2024"),
        ("MSFT", "2023"),
        ("MSFT", "2024"),
    }


def test_decompose_single_entity_single_year_keeps_original_filters():
    query = "Apple fiscal year 2024 total net sales"
    assert decompose_query(query) == [
        {
            "query": query,
            "filters": {"ticker": ["AAPL"], "fiscal_year": ["2024"], "fiscal_period": ["FY"]},
        }
    ]
