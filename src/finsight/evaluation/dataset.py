"""JSONL evaluation dataset loading; source-level legacy labels are not qrels."""

import json
from pathlib import Path


def load_dataset(path: str | Path) -> list[dict]:
    rows = []
    for number, line in enumerate(Path(path).read_text().splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row.get("question"), str) or not row["question"].strip():
            raise ValueError(f"line {number}: question must be non-empty")
        qrels = row.get("qrels", {})
        if not isinstance(qrels, dict) or any(
            not isinstance(v, (int, float)) or v < 0 for v in qrels.values()
        ):
            raise ValueError(f"line {number}: qrels must map evidence IDs to non-negative grades")
        rows.append({**row, "qrels": qrels})
    return rows
