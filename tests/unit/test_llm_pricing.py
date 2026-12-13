from decimal import Decimal

from finsight.llm.pricing import calculate_cost
from finsight.llm.types import Usage, UsageProvenance


def test_price_calculation_uses_configured_rates_and_version(tmp_path):
    path = tmp_path / "pricing.yaml"
    path.write_text(
        "version: test-v1\ncurrency: USD\nmodels:\n  ollama/model:\n    input_per_million: 1.5\n    output_per_million: 3\n"
    )
    result = calculate_cost(
        "ollama", "model", Usage(200, 100, provenance=UsageProvenance.REPORTED), path
    )
    assert result.amount == Decimal("0.0006")
    assert result.price_table_version == "test-v1"
    assert result.provenance == UsageProvenance.ESTIMATED


def test_unknown_model_or_partial_usage_has_unavailable_cost(tmp_path):
    path = tmp_path / "pricing.yaml"
    path.write_text("version: v1\nmodels: {}\n")
    assert calculate_cost("ollama", "unknown", Usage(1, 1), path).amount is None
    assert calculate_cost("ollama", "known", Usage(input_tokens=3), path).amount is None
