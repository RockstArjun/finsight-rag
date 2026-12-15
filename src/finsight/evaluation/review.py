"""Safe persistence for human-reviewed evidence relevance judgments."""

from __future__ import annotations

import fcntl
import json
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from finsight.evaluation.dataset import load_dataset


class EvaluationReviewStore:
    """Manage reviewer-owned JSONL labels with process-safe atomic updates."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.lock_path = self.path.with_suffix(self.path.suffix + ".lock")

    def list_queries(self) -> list[dict]:
        return [
            {
                "id": row.get("id", f"query-{index}"),
                "question": row["question"],
                "category": row.get("category", "uncategorized"),
                "filters": row.get("filters") or {},
                "judgment_status": row.get("judgment_status", "unreviewed"),
                "qrel_count": len(row.get("qrels") or {}),
                "draft_qrel_count": len(row.get("draft_qrels") or {}),
                "judged_evidence_count": len(row.get("reviewed_judgments") or {}),
                "draft_judgment_count": len(row.get("draft_judgments") or {}),
                "judgments": (
                    row.get("draft_judgments") or row.get("reviewed_judgments") or {}
                ),
                "notes": row.get("annotation_notes", ""),
            }
            for index, row in enumerate(load_dataset(self.path))
        ]

    def get_query(self, query_id: str) -> dict:
        for index, row in enumerate(load_dataset(self.path)):
            if row.get("id", f"query-{index}") == query_id:
                return row
        raise KeyError("Evaluation query was not found.")

    def save_judgments(
        self,
        query_id: str,
        evidence_grades: dict[str, int],
        *,
        complete: bool,
        notes: str = "",
        valid_evidence_ids: set[str] | None = None,
    ) -> dict:
        if len(evidence_grades) > 500:
            raise ValueError("A review can contain at most 500 evidence judgments.")
        if any(not 0 <= grade <= 3 for grade in evidence_grades.values()):
            raise ValueError("Evidence relevance grades must be 0, 1, 2, or 3.")
        if valid_evidence_ids is not None:
            unknown = set(evidence_grades) - valid_evidence_ids
            if unknown:
                raise ValueError("Judgments may only reference evidence in the active corpus.")

        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        with self.lock_path.open("a+") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                rows = load_dataset(self.path)
                target = next(
                    (row for index, row in enumerate(rows)
                     if row.get("id", f"query-{index}") == query_id),
                    None,
                )
                if target is None:
                    raise KeyError("Evaluation query was not found.")

                positive_qrels = {key: grade for key, grade in evidence_grades.items() if grade > 0}
                target["draft_judgments"] = dict(evidence_grades)
                target["draft_qrels"] = positive_qrels
                target["judgment_status"] = (
                    ("reviewed_evidence" if positive_qrels else "reviewed_no_relevant")
                    if complete else "in_progress"
                )
                if complete:
                    target["reviewed_judgments"] = dict(evidence_grades)
                    target["qrels"] = positive_qrels
                    target["reviewed_at"] = datetime.now(UTC).isoformat()
                else:
                    # Incomplete drafts never enter metric denominators.
                    target["qrels"] = {}
                    target["reviewed_judgments"] = {}
                    target["reviewed_at"] = None
                target["judgment_updated_at"] = datetime.now(UTC).isoformat()
                target["annotation_notes"] = notes.strip()

                fd, temporary_name = tempfile.mkstemp(
                    prefix=f".{self.path.name}.", suffix=".tmp", dir=self.path.parent
                )
                try:
                    with os.fdopen(fd, "w", encoding="utf-8") as output:
                        for row in rows:
                            output.write(json.dumps(row, ensure_ascii=False) + "\n")
                        output.flush()
                        os.fsync(output.fileno())
                    os.replace(temporary_name, self.path)
                except BaseException:
                    try:
                        os.unlink(temporary_name)
                    except FileNotFoundError:
                        pass
                    raise
                return {
                    "id": query_id,
                    "judgment_status": target["judgment_status"],
                    "qrel_count": len(target["qrels"]),
                    "draft_qrel_count": len(target["draft_qrels"]),
                    "judgment_updated_at": target["judgment_updated_at"],
                }
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


__all__ = ["EvaluationReviewStore"]
