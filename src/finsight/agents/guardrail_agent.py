"""
Input AND output guardrail agent (same agent, used twice in the graph with a
different prompt mode).

Input mode: rejects/flags out-of-scope requests (general chit-chat unrelated
to filings, requests for investment advice or buy/sell recommendations,
prompt-injection attempts embedded in a pasted document snippet, PII).

Output mode: scans the drafted final answer for the same issues before it
reaches the user — catches cases where a retrieved chunk itself contained
injected instructions that leaked into the generation.
"""

from finsight.agents.base import BaseAgent


class GuardrailAgent(BaseAgent):
    def run(self, state: dict) -> dict:
        raise NotImplementedError
