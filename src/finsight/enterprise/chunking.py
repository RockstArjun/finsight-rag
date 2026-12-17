"""Lightweight paragraph-aware chunker for tenant private documents."""

from __future__ import annotations

import hashlib
import re
import uuid
from typing import Any

_DEFAULT_MAX_CHARS = 1_800
_DEFAULT_OVERLAP_CHARS = 200


def _stable_uuid(seed: str) -> str:
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    return str(uuid.UUID(bytes=digest[:16], version=5))


def _estimate_tokens(text: str) -> int:
    # ~4 chars per token matches standard English/financial prose approximations
    # without requiring external tokenizer downloads at runtime.
    return max(1, (len(text) + 3) // 4)


def chunk_private_document(
    *,
    org_id: str,
    document_id: str,
    title: str,
    filename: str,
    content: str,
    ticker: str | None = None,
    doc_type: str = "PRIVATE_FILING",
    max_chars: int = _DEFAULT_MAX_CHARS,
    overlap_chars: int = _DEFAULT_OVERLAP_CHARS,
) -> list[dict[str, Any]]:
    """Split a tenant-uploaded document into metadata-tagged chunks without heavy dependencies."""
    normalized = content.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not normalized:
        raise ValueError("Document content must not be empty.")
    if max_chars < 200:
        raise ValueError("max_chars must be at least 200.")

    paragraphs = [part.strip() for part in re.split(r"\n{2,}", normalized) if part.strip()]
    if not paragraphs:
        raise ValueError("Document content must not be empty.")

    raw_chunks: list[str] = []
    buffer: list[str] = []
    buffer_len = 0

    for paragraph in paragraphs:
        # Split oversized paragraphs so every chunk respects max_chars.
        slices = (
            [paragraph[i : i + max_chars] for i in range(0, len(paragraph), max_chars)]
            if len(paragraph) > max_chars
            else [paragraph]
        )
        for piece in slices:
            projected = buffer_len + (2 if buffer else 0) + len(piece)
            if buffer and projected > max_chars:
                closed = "\n\n".join(buffer)
                raw_chunks.append(closed)
                tail = closed[-overlap_chars:].strip() if overlap_chars > 0 else ""
                buffer = [tail, piece] if tail else [piece]
                buffer_len = sum(len(item) for item in buffer) + (2 if len(buffer) > 1 else 0)
            else:
                buffer.append(piece)
                buffer_len = sum(len(item) for item in buffer) + max(0, 2 * (len(buffer) - 1))

    if buffer:
        raw_chunks.append("\n\n".join(buffer))

    clean_ticker = ticker.strip().upper() if ticker and ticker.strip() else None
    clean_doc_type = doc_type.strip().upper() or "PRIVATE_FILING"
    parent_id = _stable_uuid(f"private-parent:{org_id}:{document_id}")

    chunks: list[dict[str, Any]] = []
    for idx, text in enumerate(raw_chunks):
        chunk_id = _stable_uuid(f"private-chunk:{org_id}:{document_id}:{idx}:{text}")
        metadata: dict[str, Any] = {
            "visibility": "private",
            "tenant_id": str(org_id),
            "document_id": str(document_id),
            "source_file": filename.strip(),
            "title": title.strip(),
            "doc_type": clean_doc_type,
            "section": title.strip(),
            "parent_id": parent_id,
            "chunk_index": idx,
        }
        if clean_ticker is not None:
            metadata["ticker"] = clean_ticker
        chunks.append(
            {
                "chunk_id": chunk_id,
                "text": text,
                "chunk_type": "prose",
                "token_count": _estimate_tokens(text),
                "chunk_index": idx,
                "metadata": metadata,
            }
        )
    return chunks
