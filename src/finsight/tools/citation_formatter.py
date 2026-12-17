"""
Deterministic post-processing node: takes the generator's inline citation
markers and the chunk metadata used, and renders a final reference list
(company, doc type, fiscal period, section, page) appended to the answer.
Not an LLM agent — pure formatting logic so citations are never paraphrased
or altered after grading has already verified them.
"""


def format_citations(answer_text: str, used_chunks: list[dict]) -> str:
    if not used_chunks:
        return answer_text.strip()
    citations = []
    for index, chunk in enumerate(used_chunks, start=1):
        metadata = chunk.get("metadata", chunk)
        ticker = metadata.get("ticker", "Unknown issuer")
        form = metadata.get("doc_type", metadata.get("form", "filing"))
        year = metadata.get("fiscal_year", metadata.get("year", "year unavailable"))
        section = metadata.get("section", "section unavailable")
        citations.append(f"[{index}] {ticker} · {form} · {year} · {section}")
    return f"{answer_text.strip()}\n\nSources\n" + "\n".join(citations)
