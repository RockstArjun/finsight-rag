"""Deterministic claim-level and numeric faithfulness evaluator for RAG outputs."""

from __future__ import annotations

import re
from typing import Any

from finsight.observability.citation_validator import validate_citations

_ID_MARKER_RE = re.compile(r"\[ID\s+([^\]\s]+)\]", re.IGNORECASE)
_NUMBER_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_])(\$?\s*[+-]?\d[\d,]*(?:\.\d+)?)"
    r"(?:\s*(%|percent\b|bps\b|trillion\b|billion\b|million\b|thousand\b|bn\b|T\b|B\b|M\b|K\b))?",
)
_YEAR_PREFIX_RE = re.compile(r"(?:fy|fiscal(?:\s+year)?|item|note|10-k|10-q)\s*[-–]?\s*$", re.IGNORECASE)
_ABSTENTION_RE = re.compile(
    r"\b(?:insufficient evidence|cannot determine|unable to (?:determine|answer|verify)|"
    r"does not (?:contain|state|disclose|provide)|not disclosed|no matching filing evidence|"
    r"cannot provide (?:personalized )?investment advice)\b",
    re.IGNORECASE,
)

_UNIT_MULTIPLIERS: dict[str, float] = {
    "trillion": 1e12,
    "t": 1e12,
    "billion": 1e9,
    "bn": 1e9,
    "b": 1e9,
    "million": 1e6,
    "m": 1e6,
    "thousand": 1e3,
    "k": 1e3,
}


def detect_text_scale(text: str) -> float:
    """Detect implicit unit scales in SEC tables such as '(in millions)' or '(in billions)'."""
    lowered = (text or "").lower()
    if re.search(r"\bin\s+billions\b", lowered):
        return 1e9
    if re.search(r"\bin\s+millions\b", lowered):
        return 1e6
    if re.search(r"\bin\s+thousands\b", lowered):
        return 1e3
    return 1.0


def extract_numeric_mentions(text: str, default_scale: float = 1.0) -> list[dict[str, Any]]:
    """Extract normalized financial quantities, percentages, and basis points from text."""
    cleaned = _ID_MARKER_RE.sub(" ", text or "")
    mentions: list[dict[str, Any]] = []

    for match in _NUMBER_TOKEN_RE.finditer(cleaned):
        raw_num = match.group(1) or ""
        unit_raw = (match.group(2) or "").strip()
        prefix = cleaned[max(0, match.start() - 16) : match.start()]

        has_dollar = "$" in raw_num
        num_str = raw_num.replace("$", "").replace(",", "").strip()
        try:
            raw_val = float(num_str)
        except ValueError:
            continue

        unit_key = unit_raw.lower()
        is_calendar_year = (
            not has_dollar
            and not unit_key
            and "," not in raw_num
            and "." not in raw_num
            and 1980 <= raw_val <= 2039
        )
        if is_calendar_year or _YEAR_PREFIX_RE.search(prefix):
            continue

        # Skip small plain counts without currency, decimals, commas, or units (e.g., "3 segments").
        is_small_plain_int = (
            not has_dollar
            and not unit_key
            and "," not in raw_num
            and "." not in raw_num
            and abs(raw_val) < 100
        )
        if is_small_plain_int:
            continue

        raw_token = match.group(0).strip()
        if unit_key in {"%", "percent"}:
            mentions.append(
                {
                    "raw": raw_token,
                    "kind": "percent",
                    "raw_value": raw_val,
                    "scaled_value": raw_val,
                    "explicit_unit": "%",
                }
            )
        elif unit_key == "bps":
            mentions.append(
                {
                    "raw": raw_token,
                    "kind": "bps",
                    "raw_value": raw_val,
                    "scaled_value": raw_val,
                    "explicit_unit": "bps",
                }
            )
        else:
            explicit_mult = _UNIT_MULTIPLIERS.get(unit_key)
            multiplier = explicit_mult if explicit_mult is not None else default_scale
            mentions.append(
                {
                    "raw": raw_token,
                    "kind": "scalar",
                    "raw_value": raw_val,
                    "scaled_value": raw_val * multiplier,
                    "explicit_unit": unit_key or None,
                }
            )
    return mentions


def _mention_matches_evidence(
    answer_mention: dict[str, Any],
    evidence_mentions: list[dict[str, Any]],
    *,
    evidence_has_scale: bool,
) -> bool:
    kind = answer_mention["kind"]
    a_raw = float(answer_mention["raw_value"])
    a_scaled = float(answer_mention["scaled_value"])

    for ev in evidence_mentions:
        e_kind = ev["kind"]
        e_raw = float(ev["raw_value"])
        e_scaled = float(ev["scaled_value"])

        if kind == "percent":
            if e_kind == "percent" and abs(a_raw - e_raw) <= 0.15:
                return True
            if e_kind == "scalar" and ev["explicit_unit"] is None and abs(a_raw - e_raw) <= 0.15:
                return True
            continue

        if kind == "bps":
            if e_kind == "bps" and abs(a_raw - e_raw) <= 1.0:
                return True
            continue

        if e_kind != "scalar":
            continue

        rel_tol = max(1e-9, abs(e_scaled)) * 0.015
        if abs(a_scaled - e_scaled) <= rel_tol:
            return True

        # Allow un-suffixed answer scalars (e.g. "$391,035") when matching an "(in millions)" cell.
        if (
            answer_mention["explicit_unit"] is None
            and evidence_has_scale
            and abs(a_raw - e_raw) <= max(1e-9, abs(e_raw)) * 0.015
        ):
            return True

    return False


def _split_claim_sentences(answer_text: str) -> list[str]:
    stripped = (answer_text or "").strip()
    if not stripped:
        return []
    parts = re.split(r"(?<=[.!?])\s+|\n+", stripped)
    return [part.strip() for part in parts if len(part.strip()) > 3]


def evaluate_faithfulness(answer_text: str, evidence: list[dict[str, Any]]) -> dict[str, Any]:
    """Deterministically verify claim citations and financial numbers against retrieved evidence."""
    citation_report = validate_citations(answer_text, evidence)
    evidence_by_id = {
        str(item["chunk_id"]): str(item.get("text") or "")
        for item in evidence
        if item.get("chunk_id")
    }
    abstention_detected = bool(_ABSTENTION_RE.search(answer_text or ""))

    evidence_numbers_by_id: dict[str, tuple[list[dict[str, Any]], bool]] = {}
    for cid, text in evidence_by_id.items():
        scale = detect_text_scale(text)
        evidence_numbers_by_id[cid] = (extract_numeric_mentions(text, default_scale=scale), scale > 1.0)

    claims: list[dict[str, Any]] = []
    hallucinated_numbers: list[str] = []
    total_numeric_checks = 0
    matched_numeric_checks = 0

    for sentence in _split_claim_sentences(answer_text):
        cited = [m.strip() for m in _ID_MARKER_RE.findall(sentence)]
        cited_unique = list(dict.fromkeys(cited))
        valid_in_sent = [cid for cid in cited_unique if cid in evidence_by_id]
        unknown_in_sent = [cid for cid in cited_unique if cid not in evidence_by_id]
        sent_numbers = extract_numeric_mentions(sentence, default_scale=1.0)

        # Standalone abstentions with no citations are honest abstentions rather than unsupported claims.
        if not cited_unique and _ABSTENTION_RE.search(sentence):
            continue

        mismatched: list[str] = []
        if not cited_unique:
            status = "uncited"
            for item in sent_numbers:
                total_numeric_checks += 1
                mismatched.append(item["raw"])
                hallucinated_numbers.append(item["raw"])
        elif unknown_in_sent:
            status = "invalid_citation"
            for item in sent_numbers:
                total_numeric_checks += 1
                mismatched.append(item["raw"])
                hallucinated_numbers.append(item["raw"])
        else:
            combined_ev_nums: list[dict[str, Any]] = []
            any_scaled = False
            for cid in valid_in_sent:
                nums, has_scale = evidence_numbers_by_id[cid]
                combined_ev_nums.extend(nums)
                any_scaled = any_scaled or has_scale
            for item in sent_numbers:
                total_numeric_checks += 1
                if _mention_matches_evidence(
                    item, combined_ev_nums, evidence_has_scale=any_scaled
                ):
                    matched_numeric_checks += 1
                else:
                    mismatched.append(item["raw"])
                    hallucinated_numbers.append(item["raw"])
            status = "numeric_mismatch" if mismatched else "supported"

        claims.append(
            {
                "sentence": sentence,
                "status": status,
                "cited_ids": valid_in_sent,
                "unknown_ids": unknown_in_sent,
                "numeric_mentions": [item["raw"] for item in sent_numbers],
                "mismatched_numbers": mismatched,
            }
        )

    total_claims = len(claims)
    supported_claims = sum(1 for claim in claims if claim["status"] == "supported")
    numeric_mismatch_count = sum(1 for claim in claims if claim["status"] == "numeric_mismatch")
    unsupported_claims = total_claims - supported_claims

    if total_claims == 0:
        faithfulness_score = 1.0 if abstention_detected else 0.0
    else:
        faithfulness_score = round(supported_claims / total_claims, 4)

    numeric_accuracy = (
        round(matched_numeric_checks / total_numeric_checks, 4)
        if total_numeric_checks > 0
        else 1.0
    )

    return {
        "faithfulness_score": faithfulness_score,
        "numeric_accuracy": numeric_accuracy,
        "citation_coverage": citation_report["citation_coverage"],
        "supported_claim_count": supported_claims,
        "unsupported_claim_count": unsupported_claims,
        "numeric_mismatch_count": numeric_mismatch_count,
        "total_claim_count": total_claims,
        "abstention_detected": abstention_detected,
        "valid_citation_count": citation_report["valid_citation_count"],
        "invalid_citation_count": citation_report["invalid_citation_count"],
        "unknown_ids": citation_report["unknown_ids"],
        "hallucinated_numbers": hallucinated_numbers,
        "claims": claims,
    }
