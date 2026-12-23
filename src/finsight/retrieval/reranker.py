"""Lazy reranker supporting both CrossEncoder and sub-10ms table-aware scoring."""

from __future__ import annotations

import math
import re
from threading import Lock

from finsight.retrieval.query_expansion import expand_financial_query

_prediction_lock = Lock()
_SUPPORTED_BACKENDS = {"cross_encoder", "fast_table_aware"}

_TABLE_SEPARATOR_RE = re.compile(r"^\s*\|?(?:\s*:?-{2,}:?\s*\|)+\s*(?::?-{2,}:?\s*\|?)?\s*$")
_TOKEN_RE = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?%?")
_YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
_NUMBER_RE = re.compile(r"(?:\$\s*)?\d[\d,]*(?:\.\d+)?%?")
_QUANT_INTENT_TOKENS = frozenset(
    {
        "revenue",
        "sales",
        "margin",
        "gross",
        "operating",
        "expense",
        "expenses",
        "r&d",
        "research",
        "development",
        "income",
        "cost",
        "percentage",
        "percent",
        "how",
        "much",
        "compare",
        "change",
        "capex",
        "spending",
    }
)


def normalize_table_for_rerank(text: str) -> str:
    """Convert Markdown pipe tables into cleaner key-value text while dropping separators."""
    raw = str(text or "")
    if "|" not in raw:
        return " ".join(raw.split())

    cleaned_lines: list[str] = []
    for line in raw.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if _TABLE_SEPARATOR_RE.match(stripped):
            continue
        if "|" in stripped:
            cells = [" ".join(cell.split()) for cell in stripped.strip("|").split("|")]
            cells = [cell for cell in cells if cell]
            if not cells:
                continue
            if len(cells) >= 2:
                cleaned_lines.append(f"{cells[0]}: {' '.join(cells[1:])}")
            else:
                cleaned_lines.append(cells[0])
        else:
            cleaned_lines.append(" ".join(stripped.split()))
    return "\n".join(cleaned_lines)


def _tokenize_terms(text: str) -> list[str]:
    return [tok for tok in _TOKEN_RE.findall(text.lower()) if len(tok) > 1 or tok.isdigit()]


class FastTableAwareScorer:
    """Deterministic sub-10ms scorer emphasizing normalized financial table and phrase alignment."""

    def predict(self, pairs: list[tuple[str, str]], batch_size: int = 4) -> list[float]:
        del batch_size
        scores: list[float] = []
        for query, passage in pairs:
            q_lower = query.lower()
            p_lower = passage.lower()

            q_tokens = _tokenize_terms(query)
            expanded_tokens = [
                tok for tok in _tokenize_terms(expand_financial_query(query)) if tok not in q_tokens
            ]
            p_token_list = _tokenize_terms(passage)
            p_tokens = set(p_token_list)

            core_hits = sum(1 for tok in set(q_tokens) if tok in p_tokens)
            core_cov = core_hits / max(len(set(q_tokens)), 1)

            exp_hits = sum(1 for tok in set(expanded_tokens) if tok in p_tokens)
            exp_cov = exp_hits / max(len(set(expanded_tokens)), 1) if expanded_tokens else 0.0

            # Bigram overlap catches exact accounting lines like "net sales" or "gross margin".
            q_bigrams = {
                f"{q_tokens[i]} {q_tokens[i + 1]}" for i in range(max(0, len(q_tokens) - 1))
            }
            p_bigrams = {
                f"{p_token_list[i]} {p_token_list[i + 1]}"
                for i in range(max(0, len(p_token_list) - 1))
            }
            bigram_cov = len(q_bigrams & p_bigrams) / max(len(q_bigrams), 1) if q_bigrams else 0.0

            # Boost when the passage matches every year mentioned in the query.
            q_years = set(_YEAR_RE.findall(q_lower))
            year_bonus = 0.0
            if q_years:
                p_years = set(_YEAR_RE.findall(p_lower))
                year_bonus = 0.15 * (len(q_years & p_years) / len(q_years))

            # Boost quantitative / table-structured passages when the query asks for metrics.
            quant_intent = any(term in q_lower for term in _QUANT_INTENT_TOKENS)
            num_count = len(_NUMBER_RE.findall(passage))
            has_structured_values = ":" in passage or "(in millions)" in p_lower or "%" in passage
            table_bonus = 0.0
            if quant_intent and num_count >= 2:
                table_bonus = min(0.22, 0.06 * math.log1p(num_count)) + (
                    0.08 if has_structured_values else 0.0
                )

            score = (0.52 * core_cov) + (0.16 * exp_cov) + (0.20 * bigram_cov) + year_bonus + table_bonus
            scores.append(round(score, 6))
        return scores


class Reranker:
    def __init__(
        self,
        model_name: str = "BAAI/bge-reranker-v2-m3",
        top_k: int = 5,
        model=None,
        device: str = "cpu",
        max_length: int = 512,
        batch_size: int = 4,
        backend: str = "cross_encoder",
        max_candidates: int | None = None,
    ):
        if top_k < 1:
            raise ValueError("top_k must be positive")
        if max_length < 1 or batch_size < 1:
            raise ValueError("max_length and batch_size must be positive")
        if backend not in _SUPPORTED_BACKENDS:
            raise ValueError(f"unsupported reranker backend: {backend}")
        if max_candidates is not None and max_candidates < 1:
            raise ValueError("max_candidates must be positive")
        self.model_name = model_name
        self.top_k = top_k
        self.model = model
        self.device = device
        self.max_length = max_length
        self.batch_size = batch_size
        self.backend = backend
        self.max_candidates = max_candidates

    def _get_model(self):
        if self.model is None:
            if self.backend == "fast_table_aware":
                self.model = FastTableAwareScorer()
                return self.model
            try:
                from sentence_transformers import CrossEncoder

                self.model = CrossEncoder(
                    self.model_name, device=self.device, max_length=self.max_length
                )
            except Exception as exc:
                raise RuntimeError(
                    f"reranker model {self.model_name!r} is unavailable; install/cache the model first"
                ) from exc
        return self.model

    def rerank(self, query: str, candidates: list[dict]) -> list[dict]:
        if not candidates:
            return []
        pool = candidates[: self.max_candidates] if self.max_candidates is not None else candidates
        model = self._get_model()
        pairs = [(query, normalize_table_for_rerank(str(candidate["text"]))) for candidate in pool]
        with _prediction_lock:
            scores = model.predict(pairs, batch_size=self.batch_size)

        active_model_label = (
            "fast-table-aware-v1" if self.backend == "fast_table_aware" else self.model_name
        )
        final_scores: list[float] = []
        for idx, (candidate, raw_score) in enumerate(zip(pool, scores, strict=False)):
            score_val = float(raw_score)
            if self.backend == "fast_table_aware":
                prior = min(1.0, float(candidate.get("fused_score", 0.0)) * 20.0)
                if prior <= 0.0:
                    dense_rank = candidate.get("dense_rank")
                    prior = 1.0 / (float(dense_rank) if dense_rank else float(idx + 2))
                score_val = round((0.82 * score_val) + (0.18 * prior), 6)
            final_scores.append(score_val)

        scored = sorted(
            zip(pool, final_scores, strict=False),
            key=lambda pair: (-float(pair[1]), str(pair[0]["chunk_id"])),
        )

        results = []
        for chunk, score in scored[: self.top_k]:
            item = dict(chunk)
            item["rerank_score"] = float(score)
            item["reranker_model"] = active_model_label
            results.append(item)
        return results
