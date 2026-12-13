"""Explicit, versioned model pricing; unknown inputs remain unavailable."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

import yaml

from finsight.llm.types import Cost, Usage, UsageProvenance


def calculate_cost(
    provider_id: str, model_id: str, usage: Usage, path: str | Path = "configs/pricing.yaml"
) -> Cost:
    try:
        data: dict[str, Any] = yaml.safe_load(Path(path).read_text()) or {}
    except (OSError, yaml.YAMLError):
        return Cost()
    entry = (data.get("models") or {}).get(f"{provider_id}/{model_id}")
    if not entry or usage.input_tokens is None or usage.output_tokens is None:
        return Cost()
    input_rate = Decimal(str(entry["input_per_million"]))
    output_rate = Decimal(str(entry["output_per_million"]))
    amount = (
        Decimal(usage.input_tokens) * input_rate + Decimal(usage.output_tokens) * output_rate
    ) / Decimal(1_000_000)
    return Cost(
        amount=amount,
        currency=str(data.get("currency", "USD")),
        price_table_version=data.get("version"),
        provenance=UsageProvenance.ESTIMATED,
    )
