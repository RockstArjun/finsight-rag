"""
Minimal analyst-facing chat UI. Calls the FastAPI /query endpoint, renders
the answer with its citation list expandable below, and flags low-confidence
answers visually (e.g. when self-correction hit max retries).
"""

import streamlit as st

st.set_page_config(page_title="FinSight AI", page_icon=":bar_chart:")
st.title("FinSight AI — Filings Research Copilot")

# TODO: session_id management, chat history rendering, call to /query,
# citation expander, low-confidence badge.
