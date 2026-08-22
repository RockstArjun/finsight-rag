"""
Checks whether the (already grounded) draft answer actually addresses the
user's original question — catches cases where the model retrieved and
cited real facts but answered a different, adjacent question. If it fails,
loop back to the rewriter with feedback; if state["retry_count"] has hit
MAX_SELF_CORRECTION_RETRIES, surface a best-effort answer with an explicit
"low confidence" flag instead of looping forever.
"""

from finsight.agents.base import BaseAgent


class AnswerGraderAgent(BaseAgent):
    def run(self, state: dict) -> dict:
        raise NotImplementedError
