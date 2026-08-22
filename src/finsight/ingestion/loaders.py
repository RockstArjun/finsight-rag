"""
Load raw source documents (10-K/10-Q/8-K PDFs, earnings-call transcripts)
from data/raw into normalized in-memory Document objects.

Responsibilities:
- SECFilingLoader: parse PDF/HTML filings into page-level text + tables.
- TranscriptLoader: parse earnings-call transcript text into speaker-turn
  segments (needed so retrieval can cite "CEO, Q3 2025 call" not just a page).
- Attach raw provenance metadata (ticker, fiscal_year, fiscal_quarter,
  doc_type, source_url, page_number) to every loaded unit BEFORE chunking,
  since chunkers and the retriever depend on this metadata for filtering.
"""

from dataclasses import dataclass, field
from pathlib import Path
import re
from collections import Counter

from unstructured.partition.html import partition_html
from unstructured.documents.elements import Table, Title


@dataclass
class RawDocument:
    text: str
    element_type:str # "pros" or "table" 
    metadata: dict = field(default_factory=dict)  # ticker, fiscal_year, doc_type, page_number, source_url, ...


class SECFilingLoader:
    """
    Loads a single SEC filing HTML file (10-K or 10-Q) and returns a list
    of RawDocument objects — one per meaningful element (heading, paragraph,
    or table) found in the filing.
    """
    MIN_TEXT_LENGTH = 20  # skip elements shorter than this (nav junk, stray tags)
    # Matches SEC filing section headers like:
    # "Item 1A. Risk Factors", "Item 7.", "ITEM 8. FINANCIAL STATEMENTS"
    SECTION_PATTERN = re.compile(
        r"^\s*item\s+(\d+[a-z]?)\.?\s*(.*)$", re.IGNORECASE
    )
    def load(self, path: str) -> list[RawDocument]:
        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"Filing not found: {file_path}")

        ticker, doc_type, filing_date = self._parse_filename(file_path.name)
        elements = partition_html(filename=str(file_path))

        docs: list[RawDocument] = []
        current_section = "unknown"

        for element in elements:
            text = str(element).strip()

            # Check for a section header BEFORE the length filter — headers
            # like "Item 1A." can be short and would otherwise get dropped.
            if isinstance(element, Title):
                detected_section = self._detect_section(text)
                if detected_section:
                    current_section = detected_section

            if len(text) < self.MIN_TEXT_LENGTH:
                continue

            element_type = "table" if isinstance(element, Table) else "prose"

            docs.append(
                RawDocument(
                    text=text,
                    element_type=element_type,
                    metadata={
                        "source_file": file_path.name,
                        "source_path": str(file_path),
                        "ticker": ticker,
                        "doc_type": doc_type,
                        "filing_date": filing_date,
                        "section": current_section,
                    },
                )
            )

        return docs

    @classmethod
    def _detect_section(cls, text: str) -> str | None:
        """
        Returns a normalized section label like "Item 1A" if `text` looks
        like a section header, otherwise None.
        """
        match = cls.SECTION_PATTERN.match(text)
        if not match:
            return None

        item_number = match.group(1).upper()
        title = match.group(2).strip()

        if title:
            # cap title length so a mis-detected long paragraph starting
            # with "Item" doesn't produce a giant section label
            title = title[:60]
            return f"Item {item_number} - {title}"
        return f"Item {item_number}"

    @staticmethod
    def _parse_filename(filename: str) -> tuple[str, str, str]:
        """
        Parse metadata straight out of the filename convention used by
        scripts/download_filings.py: TICKER_FORM_YYYY-MM-DD.html
        e.g. "AAPL_10-K_2024-11-01.html" -> ("AAPL", "10-K", "2024-11-01")
        Falls back to "unknown" fields if the filename doesn't match.
        """
        match = re.match(r"([A-Z]+)_(10-K|10-Q|8-K)_(\d{4}-\d{2}-\d{2})", filename)
        if match:
            return match.group(1), match.group(2), match.group(3)
        return "unknown", "unknown", "unknown"


class TranscriptLoader:
    def load(self, path: str) -> list[RawDocument]:
        raise NotImplementedError
