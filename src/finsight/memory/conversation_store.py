"""
Conversation/session persistence beyond the LangGraph checkpointer — stores
resolved entity context per session (e.g. "we were discussing AAPL FY2024")
so the rewriter agent has a cheap lookup instead of re-parsing full history
every turn. SQLite for local/single-user; swap for Redis if multi-user.
"""


class ConversationStore:
    def get_session_context(self, session_id: str) -> dict:
        raise NotImplementedError

    def update_session_context(self, session_id: str, context: dict) -> None:
        raise NotImplementedError
