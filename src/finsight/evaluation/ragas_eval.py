"""
Runs the RAGAS evaluation suite against data/golden_eval_set.jsonl
(hand-curated question / ground-truth-answer / expected-source pairs).

Tracks, per run:
- faithfulness        (is the answer grounded in retrieved context?)
- answer_relevancy    (does the answer address the question?)
- context_precision    (are retrieved chunks actually relevant?)
- context_recall       (did retrieval find everything needed?)

Run this after any change to chunking, retrieval, or prompts — it's the
regression test for RAG quality, not just code correctness.
"""


def run_evaluation(eval_set_path: str, graph) -> dict:
    raise NotImplementedError
