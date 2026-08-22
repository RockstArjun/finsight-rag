"""
Deterministic post-processing node: takes the generator's inline citation
markers and the chunk metadata used, and renders a final reference list
(company, doc type, fiscal period, section, page) appended to the answer.
Not an LLM agent — pure formatting logic so citations are never paraphrased
or altered after grading has already verified them.
"""


def format_citations(answer_text: str, used_chunks: list[dict]) -> str:
    raise NotImplementedError
