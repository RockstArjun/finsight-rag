# FinSight AI — Equity Research & Filings Intelligence Copilot

A locally-run, multi-agent Retrieval-Augmented-Generation (RAG) system that lets
investment analysts ask natural-language questions over SEC filings (10-K, 10-Q,
8-K) and earnings call transcripts, and get grounded, cited, numerically-checked
answers — without any document leaving the firm's infrastructure.

Built with LangGraph (agent orchestration), LangChain (RAG primitives), and
Ollama (local LLM + embedding inference).

See `/docs` deliverables for the full architecture, agent specifications, and
build roadmap that accompany this scaffold:
- PROJECT_BLUEPRINT.md
- AGENT_SPECIFICATIONS.md

## Quickstart (once you start implementing)

1. `cp .env.example .env` and adjust if needed.
2. `docker compose up -d` — starts Ollama + Qdrant.
3. `ollama pull llama3.1:8b && ollama pull nomic-embed-text`
4. `pip install -r requirements.txt`
5. `python scripts/ingest_filings.py --ticker AAPL --form 10-K`
6. `python scripts/run_eval.py` to sanity-check retrieval quality.
7. `uvicorn finsight.api.main:app --reload` to serve the API.
8. `streamlit run ui/streamlit_app.py` for the analyst-facing chat UI.

## Project layout

See the directory tree below. Every package under `src/finsight/` maps directly
to one stage of the LangGraph pipeline described in AGENT_SPECIFICATIONS.md.
