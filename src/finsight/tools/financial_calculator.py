"""
LangChain tool exposed to the generator agent for deterministic arithmetic:
YoY growth %, gross/operating/net margin %, ratio calculations (e.g.
debt-to-equity). Takes raw figures pulled from cited chunks as structured
input — never lets the LLM "do math in its head" for any number that ends
up in the final answer.
"""

from langchain_core.tools import tool


def _percentage(numerator: float, denominator: float) -> float:
    if denominator == 0:
        raise ValueError("denominator must not be zero")
    return (numerator / denominator) * 100


@tool
def calculate_growth_rate(start_value: float, end_value: float) -> float:
    """Compute percentage growth between two values."""
    return _percentage(end_value - start_value, start_value)


@tool
def calculate_margin(numerator: float, denominator: float) -> float:
    """Compute a margin/ratio as a percentage (e.g. gross margin = gross profit / revenue)."""
    return _percentage(numerator, denominator)
