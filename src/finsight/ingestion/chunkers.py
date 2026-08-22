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
import re
import uuid

import tiktoken

from finsight.ingestion.loaders import RawDocument

_ENCODING = tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:
    return len(_ENCODING.encode(text))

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

        def flush_buffer():
            nonlocal buffer_texts, buffer_tokens,chunk_index
            if not buffer_texts:
                return None
            chunk_text = "\n\n".join(buffer_texts)
            chunk = self._build_chunk(chunk_text, prose_docs[0].metadata, chunk_index)
            chunk_index += 1
            return chunk

        for doc in prose_docs:
            doc_tokens = count_tokens(doc.text)
            # If a single element alone exceeds max_tokens (rare, but happens
            # with long unbroken narrative blocks), flush what we have and
            # let this oversized element form its own chunk rather than
            # silently truncating it.
            if doc_tokens > self.max_tokens:
                closed = flush_buffer()
                if closed:
                    chunks.append(closed)
                buffer_texts, buffer_tokens = [], 0

                chunk = self._build_chunk(doc.text, doc.metadata, chunk_index)
                chunk_index += 1
                chunks.append(chunk)
                continue
            if buffer_tokens + doc_tokens > self.max_tokens and buffer_texts:
                closed = flush_buffer()
                if closed:
                    chunks.append(closed)

                # carry overlap: take the tail of the closed chunk's text
                overlap_text = self._chunk_overlap(closed["text"], self.overlap_tokens)
                buffer_texts = [overlap_text] if overlap_text else []
                buffer_tokens = count_tokens(overlap_text) if overlap_text else 0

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
    def _build_chunk(text: str, base_metadata: dict, chunk_index: int) -> dict:
        return {
            "chunk_id": str(uuid.uuid4()),
            "text": text,
            "chunk_type": "prose",
            "token_count": count_tokens(text),
            "chunk_index": chunk_index,
            "metadata": dict(base_metadata),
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
            cleaned_text = self._clean_table_text(doc.text)
            token_count = count_tokens(cleaned_text)

            chunk = {
                "chunk_id": str(uuid.uuid4()),
                "text": cleaned_text,
                "chunk_type": "table",
                "token_count": token_count,
                "chunk_index": i,
                "metadata": dict(doc.metadata),
            }
            if token_count > self.MAX_TABLE_TOKENS:
                chunk["metadata"]["oversized"] = True

            chunks.append(chunk)

        return chunks

    @staticmethod
    def _clean_table_text(text: str) -> str:
        # Collapse runs of whitespace (SEC HTML tables often have excessive
        # spacing between cells from the original layout formatting).
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()
