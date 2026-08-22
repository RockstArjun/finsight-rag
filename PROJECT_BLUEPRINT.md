# FinSight AI — Project Blueprint

A multi-agent RAG pipeline for equity research, built with LangGraph, LangChain, and Ollama. This document is the conceptual companion to the scaffolded repository (`finsight-rag-starter.zip`) and to `AGENT_SPECIFICATIONS.md`.

## 1. The business problem

Equity research analysts, corporate finance teams, and hedge fund analysts spend a large share of their week manually reading SEC filings (10-K annual reports, 10-Q quarterly reports, 8-K material event disclosures) and earnings call transcripts to answer questions such as "how did R&D spend grow year over year," "what changed in the risk factors section since last year," or "compare gross margin trends between two competitors." Three things make this painful enough to be worth solving with software rather than Ctrl+F:

The documents are long, dense, and full of tables, so finding the right number is slow even when you know roughly where to look. Many real questions are multi-hop or comparative — they require pulling a figure from one filing, a figure from another, and computing a derived metric, which no single page of any single document answers on its own. And the cost of being wrong is high: a hallucinated number in a research note is a credibility and compliance problem, not a minor inconvenience, so any answer needs to be traceable back to an exact source.

Generic chatbots fail here for two structural reasons. They either aren't grounded in the firm's actual document set and confidently fabricate figures, or — if they are connected to a cloud LLM — they require sending material non-public or commercially sensitive filings to a third-party API, which many firms' data-governance policies won't allow.

## 2. The solution

FinSight AI is a retrieval-augmented, multi-agent system that runs entirely on local infrastructure (Ollama for both generation and embeddings), so no filing data leaves the firm's network. It ingests a firm's filings and transcripts, builds a hybrid (dense + keyword) search index over them, and answers analyst questions through a LangGraph-orchestrated pipeline that doesn't just retrieve-and-generate once — it actively checks its own retrieval quality and its own output for grounding before returning an answer, and falls back to live web search only when the internal corpus genuinely doesn't cover the question.

This combination is what makes the project a genuine vehicle for learning the full RAG landscape rather than a single technique: naive RAG, hybrid search, reranking, query decomposition, corrective RAG, self-RAG, adaptive routing, and agentic tool-calling all have a concrete reason to exist in this pipeline, rather than being bolted on for demonstration's sake.

## 3. RAG concepts this project exercises, and why each one is needed here

**Document ingestion and structure-aware chunking.** Filings mix narrative prose (Risk Factors, MD&A) with dense financial tables. Naive fixed-size chunking destroys tables by splitting them mid-row. The project needs two chunking strategies — semantic/recursive chunking for prose, and table-aware chunking that serializes each table to markdown as one atomic unit — which is a realistic lesson in why "one chunking strategy fits all documents" is usually wrong.

**Hybrid search (dense + sparse).** Financial text is full of exact tokens that matter literally — ticker symbols, GAAP line-item names, specific dollar figures. Dense embeddings are good at semantic similarity but can miss exact-term matches; BM25 is good at exact terms but blind to paraphrase. Fusing both (via reciprocal rank fusion) is the standard production pattern, and this project gives a concrete reason to implement it rather than just using a vector store alone.

**Reranking.** Hybrid retrieval over-fetches (e.g. top 12) precisely because recall matters more than precision at that stage; a cross-encoder reranker then re-scores those candidates against the actual query to cut down to the 5 that go to the LLM. This two-stage retrieve-then-rerank pattern is close to universal in serious RAG systems and is worth understanding as its own step, not folded into retrieval.

**Query rewriting and decomposition (multi-hop).** A comparative question like "compare R&D spend of Apple and Microsoft over three years" cannot be answered by retrieving once — it has to be split into independent sub-queries, each resolved against its own entity filters (ticker, fiscal year range, doc type), retrieved separately, and synthesized together. This is the difference between a RAG demo and a system that handles real analyst questions.

**Corrective RAG (CRAG).** Retrieval can fail silently — the corpus might not contain the answer at all (e.g. a question about today's stock price, which filings don't cover). A relevance-grading agent checks whether retrieved chunks are actually relevant before generation proceeds, and routes to a web-search fallback tool when they aren't, instead of letting the generator hallucinate from weak context.

**Self-RAG (groundedness and answer-quality grading).** Even with good retrieval, an LLM can still drift from the provided context or answer a slightly different question than the one asked. A hallucination-grading agent checks every claim in the draft answer against the retrieved context, and a separate answer-grading agent checks whether the (now-grounded) answer actually addresses the original question. Failures route back to query rewriting with feedback, with a bounded retry count so the loop always terminates.

**Adaptive routing.** Not every message needs the full retrieval pipeline — a follow-up clarification or an out-of-scope request shouldn't trigger a vector search. A router agent decides up front whether to retrieve, answer directly from chat history, or ask a clarifying question.

**Agentic tool use.** Growth rates, margins, and ratios should be computed, not estimated by an LLM doing mental arithmetic on retrieved numbers. The generation agent has tool-calling access to a deterministic financial-calculator tool, which is the project's hands-on introduction to agentic RAG (an LLM that decides when to call a tool mid-generation).

**Conversational memory.** Analysts ask follow-ups ("how does that compare to last year?"). The pipeline persists resolved entity context (which ticker, which fiscal period) across turns so follow-ups don't require re-stating context.

**Citation and source attribution.** Every answer must be traceable to a specific filing, fiscal period, section, and page — not just "the documents say." This is enforced as a deterministic formatting step after grading, not left to the LLM to render freely, which matters because grading verifies the cited chunks, not whatever text the LLM might paraphrase afterward.

**Guardrails.** The system must decline to give investment advice (buy/sell recommendations), must not be steered by instructions hidden inside a retrieved document (prompt injection via filing content), and should not leak PII. This is implemented as both an input check and an output check, since a malicious or unusual instruction could in principle be injected via document content rather than the user's own message.

**Evaluation.** RAG quality isn't observable from reading a few transcripts; it needs a golden evaluation set and metrics — faithfulness, answer relevancy, context precision, context recall (via the RAGAS framework) — run as a regression check any time chunking, retrieval, or prompts change.

## 4. Architecture overview

The diagram shared earlier in this conversation shows the full LangGraph state machine. In prose: a query enters through an input guardrail, then a router agent decides whether it needs retrieval at all. If it does, a query-analysis agent rewrites and (if needed) decomposes the query into sub-queries with resolved entity filters. Hybrid retrieval (vector + BM25, fused) followed by cross-encoder reranking produces a candidate context set. A relevance-grading agent checks whether that context is actually usable: if it is, generation proceeds; if it's weak, a web-search fallback tool runs instead; if it's mixed/ambiguous, control loops back to query rewriting once before falling back further.

The generation agent produces a draft answer with inline citations and can call the financial-calculator tool for any numeric computation. A hallucination-grading agent then checks the draft is fully grounded in the retrieved context; an answer-grading agent checks it actually addresses the original question. Either check failing routes back to query rewriting with feedback, bounded by a max-retries config so the system always terminates — either with a verified answer or with an explicit low-confidence flag rather than an infinite loop. A successful answer passes through deterministic citation formatting and an output guardrail before being returned.

State is carried through the graph as a single `FinSightState` TypedDict (see `src/finsight/graph/state.py` in the scaffold) — this is the contract every node reads from and writes to, and it's the first file worth reading when picking up the codebase.

## 5. Tech stack

| Layer | Choice | Why |
|---|---|---|
| Orchestration | LangGraph | Explicit state machine with conditional edges and cycles — needed for the corrective/self-correction loops, which a simple linear chain can't express. |
| RAG primitives | LangChain | Document loaders, text splitters, tool-calling abstractions, Ollama integrations. |
| LLM + embeddings | Ollama (`llama3.1:8b` generation, `nomic-embed-text` embeddings) | Local inference — no filing data leaves the network; swap models freely as local model quality improves. |
| Vector store | Qdrant | Payload filtering (ticker/fiscal_year/doc_type) needed for entity-scoped retrieval; runs locally via Docker. |
| Sparse search | `rank_bm25` | Lexical fallback for exact-term financial vocabulary. |
| Reranker | `BAAI/bge-reranker-base` via `sentence-transformers` | Open, local cross-encoder reranking. |
| Web fallback | Tavily | Search API for the corrective-RAG fallback path. |
| API | FastAPI | Thin, typed serving layer over the compiled graph. |
| UI | Streamlit | Fast analyst-facing chat interface for local demos. |
| Evaluation | RAGAS | Standard RAG-quality metrics (faithfulness, relevancy, precision, recall). |
| Document parsing | PyMuPDF, pdfplumber, `unstructured` | PDF text + table extraction for filings. |

## 6. Folder structure

```
finsight-rag/
├── README.md
├── pyproject.toml
├── requirements.txt
├── .env.example
├── docker-compose.yml        # Ollama + Qdrant
├── Makefile
├── configs/
│   ├── app.yaml               # retrieval top_k, retry limits, thresholds
│   ├── models.yaml            # Ollama + reranker model names
│   ├── logging.yaml
│   └── prompts/                # one versioned prompt template per agent
├── data/
│   ├── raw/                    # source PDFs/transcripts
│   ├── processed/               # parsed/chunked output
│   └── golden_eval_set.jsonl    # RAGAS evaluation set
├── src/finsight/
│   ├── ingestion/                # loaders, chunkers, metadata extraction, pipeline
│   ├── indexing/                  # embeddings, Qdrant client, BM25 index
│   ├── retrieval/                  # hybrid retriever, reranker, filter builder
│   ├── agents/                      # the 8 LLM-reasoning agents (see agent spec doc)
│   ├── tools/                        # financial calculator, web search, citation formatter
│   ├── graph/                         # LangGraph state schema, nodes, edges, graph builder
│   ├── memory/                         # cross-turn session/entity context
│   ├── evaluation/                      # RAGAS harness, operational metrics
│   ├── api/                              # FastAPI app, routes, schemas
│   └── utils/                              # logging, config loading
├── ui/
│   └── streamlit_app.py
├── tests/
│   ├── unit/  integration/  e2e/
├── notebooks/
└── scripts/
    ├── ingest_filings.py
    └── run_eval.py
```

This mirrors how production LangGraph/RAG repositories are typically organized: ingestion, indexing, and retrieval are kept as separate concerns from the agent/graph layer, prompts are versioned as data (YAML) rather than hardcoded strings, and the API/UI are thin clients over a single compiled graph object rather than containing any pipeline logic themselves.

## 7. Build roadmap

Build in this order — each phase produces something runnable, and each one introduces exactly one new RAG concept on top of a working baseline, rather than trying to build the full graph at once.

**Phase 0 — Environment.** `docker compose up`, pull the Ollama models, confirm Qdrant is reachable.

**Phase 1 — Ingestion.** Implement `loaders.py`, `chunkers.py` (prose first, table-aware second), `metadata_extractor.py`, and `pipeline.py` against two or three real 10-Ks. Verify chunks look right before building anything else — bad chunking poisons every later stage.

**Phase 2 — Naive RAG baseline.** Single retrieval (vector-only) → single generation, no LangGraph yet. This is your quality floor and the thing every later improvement should beat on the eval set.

**Phase 3 — Hybrid search + reranking.** Add BM25, fuse with RRF, add the cross-encoder reranker. Re-run the eval set and confirm `context_precision`/`context_recall` improve.

**Phase 4 — LangGraph skeleton.** Wire up the state schema, the router and rewriter agents, and a basic linear graph (no correction loops yet) so you have agent orchestration working end to end.

**Phase 5 — Corrective RAG.** Add the relevance grader and the web-search fallback branch.

**Phase 6 — Self-RAG.** Add the hallucination grader and answer grader, with the bounded retry loop back to the rewriter.

**Phase 7 — Agentic tool use.** Add the financial-calculator tool and wire tool-calling into the generator agent.

**Phase 8 — Guardrails.** Input and output guardrail agents.

**Phase 9 — Evaluation harness.** Build out `data/golden_eval_set.jsonl` properly (20–30 real question/answer/source triples) and run RAGAS after every subsequent change.

**Phase 10 — API, UI, packaging.** FastAPI route, Streamlit UI, README polish.

## 8. Non-functional requirements for the system as a whole

Data never leaves local infrastructure — no filing content, transcript content, or user query is sent to any non-local API except the explicit web-search fallback tool, which itself should only ever receive the rewritten search query, not raw document content. Every numeric claim in a final answer must be traceable to a specific cited chunk; the citation formatter should make it structurally impossible to emit a number without a source. The self-correction loop must be provably bounded (max retries enforced in every loop-back edge) so the system never hangs. Target end-to-end latency for a single-hop query should be a few seconds on consumer hardware (the multi-hop and self-correction paths will be slower — that's an acceptable, explicit tradeoff for higher confidence answers, and should be surfaced to the user, e.g. a "verifying..." state). The system should explicitly decline to give investment advice or recommendations rather than silently answering a reframed, safer version of the question.
