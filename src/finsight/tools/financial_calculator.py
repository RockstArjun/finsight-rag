"""
LangChain tool exposed to the generator agent for deterministic arithmetic:
YoY growth %, gross/operating/net margin %, ratio calculations (e.g.
debt-to-equity). Takes raw figures pulled from cited chunks as structured
input — never lets the LLM "do math in its head" for any number that ends
up in the final answer.
"""

from langchain_core.tools import tool


@tool
def calculate_growth_rate(start_value: float, end_value: float) -> float:
    """Compute percentage growth between two values."""
    raise NotImplementedError


@tool
def calculate_margin(numerator: float, denominator: float) -> float:
    """Compute a margin/ratio as a percentage (e.g. gross margin = gross profit / revenue)."""
    raise NotImplementedError
