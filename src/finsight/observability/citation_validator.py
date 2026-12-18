"""Deterministic inline citation validation against retrieved evidence IDs."""

from __future__ import annotations

import re
from typing import Any

_ID_MARKER_RE = re.compile(r"\[ID\s+([^\]\s]+)\]", re.IGNORECASE)


def validate_citations(answer_text: str, evidence: list[dict[str, Any]]) -> dict[str, Any]:
    """Verify inline `[ID <chunk_id>]` markers against the retrieved evidence set."""
    evidence_ids = {str(item.get("chunk_id")) for item in evidence if item.get("chunk_id")}
    cited = [match.strip() for match in _ID_MARKER_RE.findall(answer_text or "")]

    valid_ids = sorted({cid for cid in cited if cid in evidence_ids})
    unknown_ids = sorted({cid for cid in cited if cid not in evidence_ids})

    valid_count = len(valid_ids)
    invalid_count = len(unknown_ids)
    evidence_count = len(evidence_ids)

    if invalid_count > 0:
        coverage = valid_count / (valid_count + invalid_count)
    elif valid_count > 0 or evidence_count == 0:
        coverage = 1.0
    else:
        coverage = 0.0

    return {
        "valid_citation_count": valid_count,
        "invalid_citation_count": invalid_count,
        "cited_ids": valid_ids,
        "unknown_ids": unknown_ids,
        "evidence_count": evidence_count,
        "citation_coverage": round(coverage, 4),
    }
