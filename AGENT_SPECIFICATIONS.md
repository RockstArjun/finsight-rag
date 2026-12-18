# FinSight AI — Agent Specifications

> **Historical design specification only.** This document describes an early candidate LangGraph workflow (`src/finsight/graph/`, `src/finsight/agents/`, and `configs/prompts/`), which was later removed as unused scaffold. The agent runtime was instead implemented as a bounded, server-authorized workflow engine in [`src/finsight/runtime/engine.py`](src/finsight/runtime/engine.py). See [current state](docs/CURRENT_STATE.md) and the [Controlled Agent Runtime guide](docs/guides/CONTROLLED_AGENT_RUNTIME.md) for the active implementation.

This document specifies that earlier candidate LangGraph workflow: reasoning steps plus deterministic tools and retrieval nodes. The "reads" / "writes" columns below refer to keys on the previously proposed shared `FinSightState` dictionary.

A note on terminology used throughout: an **agent** here means a node that makes an LLM call and produces a reasoning-based decision or output. A **tool/utility node** is deterministic code with no LLM call (retrieval, reranking, formatting). Both are LangGraph nodes; only the former are "agents" in the strict sense, which is why the answer to "how many agents do I need to build" is 8, not 12.

---

## Summary table

| # | Node | Type | Triggers / used when |
|---|---|---|---|
| 1 | Guardrail agent (input + output modes) | LLM agent | Every query (input mode); every draft answer (output mode) |
| 2 | Router agent | LLM agent | Every query, immediately after input guardrail |
| 3 | Query rewriter / decomposer agent | LLM agent | Whenever route = "retrieve"; also the re-entry point on self-correction retries |
| 4 | Hybrid retriever | Utility node | After query rewriting, once per sub-query |
| 5 | Reranker | Utility node | Immediately after hybrid retrieval |
| 6 | Relevance grader agent | LLM agent | After reranking, before generation |
| 7 | Web search fallback | Utility/tool node | When relevance grade is "irrelevant" |
| 8 | Generator agent | LLM agent | After relevance grade passes (directly or via fallback) |
| 9 | Financial calculator tool | Utility/tool | Called by the generator agent mid-generation when arithmetic is needed |
| 10 | Hallucination grader agent | LLM agent | After every draft generation |
| 11 | Answer grader agent | LLM agent | After hallucination grade passes |
| 12 | Citation formatter | Utility node | After answer grade passes |

---

## 1. Guardrail agent

**Purpose.** Enforce scope and safety boundaries at both the entry and exit of the pipeline, using the same agent in two prompt modes.

**Functional requirements.**
- Input mode: classify the incoming query as in-scope (questions about filings/transcripts/financial metrics) or out-of-scope (general chit-chat, requests for buy/sell investment advice, requests to ignore prior instructions, attempts to extract system prompts).
- Output mode: scan the drafted final answer for the same categories, since a retrieved document chunk could itself contain injected instructions that influenced generation.
- On rejection, produce a short, clear explanation of why the request was declined rather than a silent failure.
- Never block a legitimate analytical question just because it involves numbers that could inform an investment decision — the line is "advice/recommendation" vs. "factual analysis," not "anything finance-adjacent."

**Non-functional requirements.**
- Must run on every single request (input mode) with minimal added latency — this should be a fast, focused classification call, not a long reasoning chain.
- False-positive rate (blocking legitimate research questions) should be tracked and kept low; over-blocking is a real product-quality failure, not just a safety win.
- Must not be bypassable by instructions embedded inside retrieved filing/transcript content.

**Reads:** `original_query` (input mode) / `draft_answer`, `citations` (output mode).
**Writes:** `route = "blocked"` if rejected, plus a rejection message.

---

## 2. Router agent

**Purpose.** Adaptive-RAG decision point — decide whether a query needs retrieval at all.

**Functional requirements.**
- Classify into: `retrieve` (needs filing/transcript knowledge), `direct` (answerable from chat history alone, e.g. "what fiscal year did you just mean?"), or `clarify` (too ambiguous to proceed — no company specified, no resolvable referent for a pronoun).
- When routing to `clarify`, generate the actual clarifying question to show the user, not just the classification label.

**Non-functional requirements.**
- Should be a cheap, fast classification call (small prompt, low token budget) since it runs on every retrieval-bound query.
- Must default to `clarify` rather than guessing when entity resolution is genuinely ambiguous — silently guessing the wrong company is worse than asking.

**Reads:** `original_query`, `messages`.
**Writes:** `route`.

---

## 3. Query rewriter / decomposer agent

**Purpose.** Turn a possibly ambiguous, possibly multi-hop natural-language question into one or more fully-resolved, independently-retrievable sub-queries. Also serves as the re-entry point when self-correction loops back.

**Functional requirements.**
- Contextualize: resolve pronouns and implicit references against chat history (e.g. "how did it change?" → resolved against the company/metric/period under discussion).
- Decompose: split comparative or multi-hop questions into independent sub-queries, each with its own resolved entity filters (ticker, fiscal year(s), doc type, section hint where inferable).
- On a retry re-entry (triggered by a failed hallucination or answer grade), incorporate the specific feedback from the grader that failed (e.g. "the previous answer cited a figure not present in context — broaden the fiscal year filter") rather than blindly re-running the same query.

**Non-functional requirements.**
- Must increment `retry_count` on every re-entry and must never be re-entered once `retry_count` reaches `max_self_correction_retries` (config-driven, default 2) — this is what guarantees the graph terminates.
- Decomposition should degrade gracefully: a single-entity question should produce exactly one sub-query, not be artificially split.

**Reads:** `original_query`, `messages`, session entity context, grader feedback (on retry).
**Writes:** `sub_queries`, `retry_count`.

---

## 4. Hybrid retriever (utility node)

**Purpose.** Fetch the candidate chunk set for each sub-query by combining dense vector search and BM25 keyword search.

**Functional requirements.**
- For each sub-query, run vector similarity search against Qdrant and BM25 search against the sparse index, apply the resolved entity filters as a pre-filter (ticker/fiscal_year/doc_type), and fuse the two ranked lists via reciprocal rank fusion.
- Return `top_k_retrieval` (config default 12) fused candidates per sub-query, each carrying full provenance metadata.

**Non-functional requirements.**
- No LLM call — must be fast and deterministic so it can be retried/cached cheaply.
- Must handle the zero-results case explicitly (e.g. filters too narrow) by returning an empty set rather than erroring, so the relevance grader can correctly classify it as irrelevant and trigger fallback.

**Reads:** `sub_queries`.
**Writes:** `retrieved_chunks`.

---

## 5. Reranker (utility node)

**Purpose.** Re-score the fused candidate set against the actual query using a cross-encoder, narrowing to the chunks that actually go to the LLM.

**Functional requirements.**
- Score each of the `top_k_retrieval` candidates against the query with the cross-encoder model and return the top `top_k_after_rerank` (config default 5).

**Non-functional requirements.**
- No LLM call. Should run on CPU acceptably for the target corpus size; if latency becomes an issue at scale, this is the first node to consider moving to GPU or a smaller reranker model.

**Reads:** `retrieved_chunks`.
**Writes:** `reranked_chunks`.

---

## 6. Relevance grader agent (Corrective RAG)

**Purpose.** Decide whether the reranked context is actually good enough to generate from — the core of corrective RAG.

**Functional requirements.**
- Grade each reranked chunk (or the set as a whole, depending on implementation choice) as relevant / ambiguous / irrelevant to the sub-query.
- Produce an overall routing signal: proceed to generation, trigger web-search fallback, or send one refinement pass back to the rewriter before falling back further.

**Non-functional requirements.**
- Should bias toward caution — when in doubt between "ambiguous" and "relevant," prefer "ambiguous" so a refinement pass happens rather than generating from borderline context. Financial accuracy expectations are high enough that this asymmetry is intentional.
- Must produce a routing decision that exactly one of the three branches handles — no ambiguous downstream state.

**Reads:** `reranked_chunks`, `sub_queries`.
**Writes:** `relevance_grade`.

---

## 7. Web search fallback (utility/tool node)

**Purpose.** Cover questions the internal filing corpus genuinely doesn't address — recent news, current stock price, anything outside the ingested document set.

**Functional requirements.**
- Run a web search (Tavily) using the rewritten query, and tag every result with `source_type = "web"` in its metadata so downstream citation formatting clearly distinguishes external/secondary sources from primary-source filing citations.

**Non-functional requirements.**
- Should only ever receive the rewritten search query text, never raw filing/transcript content, to avoid leaking proprietary document content into an external API call.
- Must set `used_web_fallback = True` on the state so the UI can visually flag answers that relied on it.

**Reads:** `sub_queries`.
**Writes:** `reranked_chunks` (merged/replaced), `used_web_fallback`.

---

## 8. Generator agent

**Purpose.** Synthesize the final draft answer strictly from the provided context, with tool access for any numeric computation.

**Functional requirements.**
- Generate an answer using only the retrieved/fallback context, with inline citation markers tied to specific chunk IDs.
- Call the financial-calculator tool for any growth rate, margin, or ratio calculation rather than computing it "in its head" — this is enforced by prompt instruction and checked indirectly by the hallucination grader.
- Explicitly state when context is insufficient to fully answer, rather than filling gaps from general knowledge.

**Non-functional requirements.**
- Must use the local Ollama model with function/tool-calling enabled; if the locally-available model's tool-calling reliability is weak, this is the node most worth upgrading to a larger local model first.
- Output must be structured enough (citation markers tied to chunk IDs) for the hallucination grader and citation formatter to parse deterministically.

**Reads:** `reranked_chunks`, `sub_queries`, `original_query`.
**Writes:** `draft_answer`.

---

## 9. Financial calculator tool

**Purpose.** Deterministic arithmetic tool exposed to the generator agent.

**Functional requirements.**
- Provide growth-rate and margin/ratio calculation functions that take numeric inputs (pulled from cited chunks by the generator) and return a precise computed value — never an LLM-estimated one.

**Non-functional requirements.**
- Must be a plain deterministic function exposed via LangChain's `@tool` decorator — no LLM call inside the tool itself.
- Should validate inputs (e.g. reject division by zero with a clear error) so a malformed call doesn't silently produce a wrong number.

**Reads/writes:** N/A (called by the generator agent as a function call mid-generation, not a graph node with its own state slice).

---

## 10. Hallucination grader agent (Self-RAG)

**Purpose.** Verify that the draft answer is fully grounded in the retrieved context before it goes any further.

**Functional requirements.**
- Check every factual claim and number in the draft answer against the cited chunks specifically (not the full retrieved set generally) — a citation pointing to the wrong chunk should fail this check even if some other chunk happens to support the claim.
- On failure, produce specific feedback identifying which claim is unsupported, so the rewriter/generator retry is targeted rather than a blind repeat.

**Non-functional requirements.**
- This is the highest-stakes grading step in the pipeline given the domain (financial figures) — bias toward strict grading (reject borderline-supported claims) over leniency.
- Must write structured, specific feedback (not just pass/fail) since that feedback is consumed by the rewriter agent on retry.

**Reads:** `draft_answer`, `reranked_chunks`.
**Writes:** `hallucination_grade`, retry feedback.

---

## 11. Answer grader agent (Self-RAG)

**Purpose.** Verify the (now-grounded) draft answer actually addresses the original question.

**Functional requirements.**
- Compare the draft answer against `original_query` (and the resolved sub-queries) to check the answer didn't drift to an adjacent but different question.
- On the final allowed retry (when `retry_count` has reached the configured max), instead of looping again, surface the best-effort answer with `low_confidence = True` set explicitly, rather than either looping forever or silently returning an unverified answer as if it were verified.

**Non-functional requirements.**
- Must respect the retry bound from `config.max_self_correction_retries` — this is the second of the two loop-back points that must independently enforce termination.

**Reads:** `draft_answer`, `original_query`, `retry_count`.
**Writes:** `answer_grade`, `low_confidence`.

---

## 12. Citation formatter (utility node)

**Purpose.** Deterministically render the final reference list from the chunks actually used and verified, after grading has already passed.

**Functional requirements.**
- Map each inline citation marker in the draft answer to its source chunk's metadata (company, doc type, fiscal period, section, page) and append a formatted reference list.
- Visually distinguish primary-source (filing/transcript) citations from web-fallback citations.

**Non-functional requirements.**
- Pure formatting logic, no LLM call — citations must never be paraphrased or altered after the hallucination grader has already verified the underlying claims against these exact chunks.

**Reads:** `draft_answer`, `reranked_chunks`.
**Writes:** `final_answer`, `citations`.

---

## Design principle behind this split

Every node that makes a judgment call (relevance, groundedness, answer quality, scope, intent) is an LLM agent with its own focused prompt and a single responsibility. Every node that's purely mechanical (search, fusion, reranking, formatting) is kept as plain code with no LLM call. This split matters in practice for three reasons: it keeps each prompt small and easy to evaluate/iterate on independently (see `configs/prompts/`), it keeps latency and cost down by not routing deterministic work through an LLM, and it makes the self-correction loops debuggable — when something goes wrong, you can tell from the state object exactly which single-purpose agent produced the bad judgment, rather than untangling one large do-everything prompt.
