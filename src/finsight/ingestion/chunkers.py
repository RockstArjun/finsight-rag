"""
Chunking strategies. Financial filings need TWO different strategies in the
same pipeline:

- ProseChunker: semantic/recursive chunking for narrative sections
  (Risk Factors, MD&A, Business Overview) — preserve paragraph boundaries,
  target ~400-600 tokens with ~15% overlap.
- TableChunker: table-aware chunking for financial statements — never split
  a table mid-row; serialize each table to markdown and keep it as one
  atomic chunk with row/column headers repeated for embedding context.

Every chunk must retain the parent document's metadata plus a chunk_id and
a `section` label (e.g. "Item 1A. Risk Factors") used later for citations.
"""

import hashlib
import json
import re
import uuid
from html.parser import HTMLParser

import tiktoken

from finsight.ingestion.loaders import RawDocument

_ENCODING = tiktoken.get_encoding("cl100k_base")
_CHUNK_ID_VERSION = "chunk-v1"
CHUNKER_VERSION = "chunker-v4"
_IDENTITY_METADATA_FIELDS = (
    "source_file",
    "ticker",
    "doc_type",
    "filing_date",
    "accession_number",
    "cik",
    "source_checksum",
    "parser_version",
    "chunker_version",
    "section",
)


def count_tokens(text: str) -> int:
    return len(_ENCODING.encode(text))


def _stable_chunk_id(
    text: str,
    chunk_type: str,
    chunk_index: int,
    metadata: dict,
    settings: dict,
) -> str:
    """Build a stable, versioned ID from source identity and chunk contents."""
    identity = {
        "version": _CHUNK_ID_VERSION,
        "source": {key: metadata.get(key, "") for key in _IDENTITY_METADATA_FIELDS},
        "chunk_type": chunk_type,
        "chunk_index": chunk_index,
        "settings": settings,
        "text": text,
    }
    payload = json.dumps(identity, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    digest = hashlib.sha256(payload.encode("utf-8")).digest()
    # Qdrant accepts UUIDs or unsigned integers as point IDs. Preserve a
    # canonical UUID representation while deriving its bits from SHA-256.
    return str(uuid.UUID(bytes=digest[:16], version=5))


def _stable_parent_id(metadata: dict) -> str:
    return _stable_chunk_id(
        str(metadata.get("section", "unknown")),
        "section-parent",
        0,
        metadata,
        {"parent_version": "section-parent-v1"},
    )


class ProseChunker:
    """
    Merges a sequence of prose RawDocuments into token-bounded chunks.

    Strategy: walk through the elements in order, accumulating them into a
    running buffer. When adding the next element would push the buffer over
    `max_tokens`, close the current chunk and start a new one. The last
    `overlap_tokens` worth of text from the closed chunk is carried into the
    start of the next chunk, so context isn't lost at the boundary.
    """

    def __init__(self, max_tokens: int = 500, overlap_tokens: int = 75):
        self.max_tokens = max_tokens
        self.overlap_tokens = overlap_tokens

    def split(self, documents: list[RawDocument]) -> list[dict]:
        prose_docs = [d for d in documents if d.element_type == "prose"]
        if not prose_docs:
            return []

        chunks: list[dict] = []
        buffer_texts: list[str] = []
        buffer_tokens = 0
        chunk_index = 0
        buffer_metadata: dict | None = None
        active_section: str | None = None
        settings = {"max_tokens": self.max_tokens, "overlap_tokens": self.overlap_tokens}

        def flush_buffer():
            nonlocal buffer_texts, buffer_tokens, chunk_index, buffer_metadata
            if not buffer_texts:
                return None
            chunk_text = "\n\n".join(buffer_texts)
            chunk = self._build_chunk(chunk_text, buffer_metadata or {}, chunk_index, settings)
            chunk_index += 1
            return chunk

        for doc in prose_docs:
            doc_section = doc.metadata.get("section", "unknown")
            if buffer_texts and doc_section != active_section:
                closed = flush_buffer()
                if closed:
                    chunks.append(closed)
                buffer_texts, buffer_tokens = [], 0
                buffer_metadata = None

            if not buffer_texts:
                active_section = doc_section
                buffer_metadata = dict(doc.metadata)

            doc_tokens = count_tokens(doc.text)
            # Split oversized elements on tokenizer boundaries. Keeping a
            # huge filing paragraph whole can exceed Ollama's per-input limit.
            if doc_tokens > self.max_tokens:
                closed = flush_buffer()
                if closed:
                    chunks.append(closed)
                buffer_texts, buffer_tokens = [], 0
                tokens = _ENCODING.encode(doc.text)
                total_parts = (len(tokens) + self.max_tokens - 1) // self.max_tokens
                for part_number, offset in enumerate(
                    range(0, len(tokens), self.max_tokens), start=1
                ):
                    part_text = _ENCODING.decode(tokens[offset : offset + self.max_tokens])
                    part_metadata = {
                        **doc.metadata,
                        "oversized_element_part": part_number,
                        "oversized_element_parts": total_parts,
                    }
                    chunks.append(
                        self._build_chunk(part_text, part_metadata, chunk_index, settings)
                    )
                    chunk_index += 1
                continue
            if buffer_tokens + doc_tokens > self.max_tokens and buffer_texts:
                closed = flush_buffer()
                if closed:
                    chunks.append(closed)

                # carry overlap: take the tail of the closed chunk's text
                overlap_text = self._chunk_overlap(closed["text"], self.overlap_tokens)
                buffer_texts = [overlap_text] if overlap_text else []
                buffer_tokens = count_tokens(overlap_text) if overlap_text else 0
                buffer_metadata = dict(doc.metadata)
                active_section = doc_section

            buffer_texts.append(doc.text)
            buffer_tokens += doc_tokens

        final = flush_buffer()
        if final:
            chunks.append(final)

        return chunks

    @staticmethod
    def _chunk_overlap(text: str, n_tokens: int) -> str:
        """Return the last n_tokens worth of text, decoded back to a string."""
        tokens = _ENCODING.encode(text)
        if len(tokens) <= n_tokens:
            return text
        tail_tokens = tokens[-n_tokens:]
        return _ENCODING.decode(tail_tokens)

    @staticmethod
    def _build_chunk(text: str, base_metadata: dict, chunk_index: int, settings: dict) -> dict:
        metadata = dict(base_metadata)
        metadata.setdefault("chunker_version", CHUNKER_VERSION)
        metadata.setdefault("parent_id", _stable_parent_id(metadata))
        return {
            "chunk_id": _stable_chunk_id(text, "prose", chunk_index, metadata, settings),
            "text": text,
            "chunk_type": "prose",
            "token_count": count_tokens(text),
            "chunk_index": chunk_index,
            "metadata": metadata,
        }


class TableChunker:
    """
    Each table RawDocument becomes exactly one chunk — tables are already
    atomic units coming out of the loader, so this class's job is cleanup
    (collapsing whitespace) rather than splitting or merging.
    """

    MAX_TABLE_TOKENS = 2000  # sanity cap; flag oversized tables rather than silently keep them

    def split(self, documents: list[RawDocument]) -> list[dict]:
        table_docs = [d for d in documents if d.element_type == "table"]
        chunks: list[dict] = []

        for i, doc in enumerate(table_docs):
            table_html = doc.metadata.get("table_html")
            cleaned_text, extraction_warning = self._serialize_table(table_html)
            if not cleaned_text:
                cleaned_text = self._clean_table_text(doc.text)
                extraction_warning = "structured table HTML unavailable; used extracted text"
            metadata = dict(doc.metadata)
            metadata.pop("table_html", None)
            metadata.setdefault("chunker_version", CHUNKER_VERSION)
            metadata.setdefault("parent_id", _stable_parent_id(metadata))
            if extraction_warning:
                metadata["extraction_warning"] = extraction_warning
            table_parts = self._split_table(cleaned_text)
            for part_number, table_part in enumerate(table_parts, start=1):
                token_count = count_tokens(table_part)
                part_metadata = {
                    **metadata,
                    "table_part": part_number,
                    "table_parts": len(table_parts),
                }
                chunk_index = len(chunks)
                chunk = {
                    "chunk_id": _stable_chunk_id(
                        table_part,
                        "table",
                        chunk_index,
                        part_metadata,
                        {"cleaning_version": CHUNKER_VERSION},
                    ),
                    "text": table_part,
                    "chunk_type": "table",
                    "token_count": token_count,
                    "chunk_index": chunk_index,
                    "metadata": part_metadata,
                }
                if token_count > self.MAX_TABLE_TOKENS:
                    chunk["metadata"]["oversized"] = True
                chunks.append(chunk)

        return chunks

    def _split_table(self, text: str) -> list[str]:
        """Split large markdown tables between rows and repeat their headers."""
        if count_tokens(text) <= self.MAX_TABLE_TOKENS:
            return [text]

        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if not lines or not all(line.startswith("|") for line in lines):
            return [text]

        header_size = 2 if len(lines) > 1 and re.search(r"-{3,}", lines[1]) else 1
        header = lines[:header_size]
        rows = lines[header_size:]
        if not rows:
            return [text]

        header_text = "\n".join(header)
        header_tokens = count_tokens(header_text)
        parts: list[str] = []
        current_rows: list[str] = []
        current_tokens = header_tokens
        for row in rows:
            row_tokens = count_tokens(row)
            if current_rows and current_tokens + row_tokens > self.MAX_TABLE_TOKENS:
                parts.append("\n".join([*header, *current_rows]))
                current_rows = []
                current_tokens = header_tokens
            current_rows.append(row)
            current_tokens += row_tokens
        if current_rows:
            parts.append("\n".join([*header, *current_rows]))
        return parts

    @staticmethod
    def _clean_table_text(text: str) -> str:
        # Collapse runs of whitespace (SEC HTML tables often have excessive
        # spacing between cells from the original layout formatting).
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    @staticmethod
    def _serialize_table(table_html: str | None) -> tuple[str, str | None]:
        if not table_html:
            return "", None
        parser = _MarkdownTableParser()
        try:
            parser.feed(table_html)
            parser.close()
        except Exception:  # noqa: BLE001 - keep source text when malformed table HTML cannot parse.
            return "", "structured table HTML could not be parsed; used extracted text"
        return parser.markdown(), None


class _MarkdownTableParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows: list[list[str]] = []
        self.current_row: list[str] | None = None
        self.current_cell: list[str] | None = None
        self.header_rows: set[int] = set()

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == "tr":
            self.current_row = []
        elif tag in {"td", "th"} and self.current_row is not None:
            self.current_cell = []
            if tag == "th":
                self.header_rows.add(len(self.rows))

    def handle_data(self, data):
        if self.current_cell is not None:
            normalized = re.sub(r"\s+", " ", data).strip()
            if normalized:
                self.current_cell.append(normalized)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in {"td", "th"} and self.current_cell is not None:
            assert self.current_row is not None
            self.current_row.append(" ".join(self.current_cell).replace("|", "\\|"))
            self.current_cell = None
        elif tag == "tr" and self.current_row is not None:
            if self.current_row:
                self.rows.append(self.current_row)
            self.current_row = None

    def markdown(self) -> str:
        if not self.rows:
            return ""
        width = max(map(len, self.rows))
        rows = [row + [""] * (width - len(row)) for row in self.rows]
        rendered = []
        for index, row in enumerate(rows):
            rendered.append("| " + " | ".join(row) + " |")
            if index == 0 and index in self.header_rows:
                rendered.append("| " + " | ".join(["---"] * width) + " |")
        return "\n".join(rendered)
