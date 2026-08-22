import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage

from finsight.ingestion.pipeline import build_vectorstore

SYSTEM_PROMPT = """You are a financial research assistant. Answer the user's \
question using ONLY the context provided below. Every factual claim and \
number in your answer must come directly from the context.

If the context doesn't contain enough information to answer, say so \
explicitly rather than guessing or using outside knowledge.

If the question asks for investment advice or a recommendation (e.g. \
whether to buy/sell/hold a stock), politely decline to give that advice \
and explain that you can only provide factual information from filings.

After your answer, list which source(s) you used in the format:
[Source: <ticker> <doc_type> <filing_date>, section: <section>]
"""

USER_TEMPLATE = """Context:
{context}

Question: {question}
"""


def format_context(chunks: list[dict]) -> str:
    parts = []
    for i, chunk in enumerate(chunks, 1):
        meta = chunk["metadata"]
        header = f"[{i}] {meta.get('ticker')} {meta.get('doc_type')} ({meta.get('filing_date')}) — {meta.get('section', 'unknown section')}"
        parts.append(f"{header}\n{chunk['text']}")
    return "\n\n---\n\n".join(parts)


def run_naive_rag(question: str, k: int = 5, vector_store=None) -> dict:
    """
    Runs the full naive pipeline and returns a structured result — the
    reusable core that both the CLI script and run_eval.py call into.
    """
    vector_store = vector_store or build_vectorstore()

    retrieved = vector_store.similarity_search(question, k=k)

    if not retrieved:
        return {
            "question": question,
            "retrieved_chunks": [],
            "answer": "",
            "error": "no_results",
        }

    context = format_context(retrieved)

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
        "retrieved_chunks": retrieved,
        "answer": response.content,
        "error": None,
    }


def ask(question: str, k: int = 5) -> None:
    """CLI-friendly wrapper — prints instead of returning."""
    print(f"\n🔍 Searching for: {question!r}")
    result = run_naive_rag(question, k=k)

    if result["error"] == "no_results":
        print("❌ No results found in Qdrant. Did ingestion run correctly?")
        return

    print(f"\n📄 Retrieved {len(result['retrieved_chunks'])} chunks:")
    for i, r in enumerate(result["retrieved_chunks"], 1):
        meta = r["metadata"]
        print(f"  [{i}] score={r['score']:.3f}  {meta.get('ticker')} {meta.get('doc_type')} {meta.get('filing_date')}  ({r['text'][:60]}...)")

    print("\n🤖 Generated answer:\n")
    print("=" * 60)
    print(result["answer"])
    print("=" * 60)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        question = " ".join(sys.argv[1:])
    else:
        question = "What was Apple's total net sales in fiscal year 2024?"

    ask(question)