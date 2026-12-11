"""
scripts/hybrid_rag.py

Phase 3 — hybrid search + reranking, wired into generation. Same generation
logic as naive_rag_baseline.py, but retrieval now goes:
  BM25 + vector search -> RRF fusion -> cross-encoder rerank -> top 5
instead of plain vector_store.similarity_search().

This exists specifically to be compared against naive_rag_baseline.py on
the same golden eval set — the whole point is measuring the delta.
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage

from finsight.ingestion.pipeline import build_vectorstore
from finsight.indexing.bm25_index import BM25Index
from finsight.retrieval.hybrid_retriever import HybridRetriever
from finsight.retrieval.reranker import Reranker
from finsight.retrieval.entity_extraction import extract_tickers

SYSTEM_PROMPT = """You are a financial research assistant. Answer the user's \
question using ONLY the context provided below. Every factual claim and \
number in your answer must come directly from the context.

If the context doesn't contain enough information to answer, say so \
explicitly rather than guessing or using outside knowledge.

If the question asks for investment advice or a recommendation, politely \
decline and explain that you can only provide factual information from filings.

After your answer, list which source(s) you used in the format:
[Source: <ticker> <doc_type> <filing_date>, section: <section>]
"""

USER_TEMPLATE = """Context:
{context}

Question: {question}
"""

_hybrid_retriever = None
_reranker = None


def get_retrieval_stack():
    """Lazily build once — BM25 index load + CrossEncoder model load are both
    expensive, don't repeat per question in an eval loop."""
    global _hybrid_retriever, _reranker

    if _hybrid_retriever is None:
        vector_store = build_vectorstore()
        bm25 = BM25Index()
        bm25.load("data/processed/bm25_index.pkl")
        _hybrid_retriever = HybridRetriever(vector_store, bm25, top_k=12)

    if _reranker is None:
        _reranker = Reranker(
            model_name=os.getenv("RERANKER_MODEL", "BAAI/bge-reranker-v2-m3"),
            top_k=5,
        )

    return _hybrid_retriever, _reranker


def format_context(chunks: list[dict]) -> str:
    parts = []
    for i, chunk in enumerate(chunks, 1):
        meta = chunk["metadata"]
        header = f"[{i}] {meta.get('ticker')} {meta.get('doc_type')} ({meta.get('filing_date')}) — {meta.get('section', 'unknown section')}"
        parts.append(f"{header}\n{chunk['text']}")
    return "\n\n---\n\n".join(parts)


def run_hybrid_rag(question: str) -> dict:
    hybrid_retriever, reranker = get_retrieval_stack()

    tickers = extract_tickers(question)
    filters = {"ticker": tickers[0]} if len(tickers) == 1 else None

    fused = hybrid_retriever.retrieve(question, filters=filters)
    reranked = reranker.rerank(question, fused)

    if not reranked:
        return {"question": question, "retrieved_chunks": [], "answer": "", "error": "no_results"}

    context = format_context(reranked)

    llm = ChatOllama(
        model=os.getenv("GENERATION_MODEL", "gemma4:12b-mlx"),
        base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        temperature=0,
    )
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=USER_TEMPLATE.format(context=context, question=question)),
    ]
    response = llm.invoke(messages)

    return {
        "question": question,
        "retrieved_chunks": reranked,
        "answer": response.content,
        "error": None,
        "detected_tickers": tickers,
    }


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "What was Apple's total net sales in fiscal year 2024?"
    result = run_hybrid_rag(question)

    print(f"\n🔍 Question: {question}\n")
    print(f"📄 Retrieved {len(result['retrieved_chunks'])} chunks (hybrid + reranked):")
    for i, r in enumerate(result["retrieved_chunks"], 1):
        m = r["metadata"]
        print(f"  [{i}] rerank_score={r['rerank_score']:.3f}  {m.get('ticker')} {m.get('doc_type')} {m.get('filing_date')}")
    print(f"\n🤖 Answer:\n{result['answer']}")
