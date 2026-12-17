import pytest

from finsight.tools.citation_formatter import format_citations
from finsight.tools.financial_calculator import calculate_growth_rate, calculate_margin


def test_growth_rate_is_deterministic_percentage():
    assert calculate_growth_rate.invoke({"start_value": 100, "end_value": 125}) == 25


def test_margin_is_deterministic_percentage():
    assert calculate_margin.invoke({"numerator": 35, "denominator": 100}) == 35


@pytest.mark.parametrize("tool,args", [
    (calculate_growth_rate, {"start_value": 0, "end_value": 12}),
    (calculate_margin, {"numerator": 12, "denominator": 0}),
])
def test_calculations_reject_zero_denominators(tool, args):
    with pytest.raises(ValueError, match="denominator"):
        tool.invoke(args)


def test_citation_formatter_preserves_answer_and_adds_source_metadata():
    answer = format_citations("Revenue increased.", [{
        "metadata": {"ticker": "ACME", "doc_type": "10-K", "fiscal_year": 2025, "section": "Item 7"}
    }])
    assert answer.startswith("Revenue increased.")
    assert "[1] ACME · 10-K · 2025 · Item 7" in answer


def test_citation_formatter_handles_no_evidence():
    assert format_citations("No evidence.", []) == "No evidence."
