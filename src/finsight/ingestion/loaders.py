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

import re
from dataclasses import dataclass, field
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace

from unstructured.documents.elements import Table
from unstructured.partition.html import partition_html

PARSER_VERSION = "sec-html-v3"


@dataclass
class _FallbackElement:
    text: str
    element_type: str = "prose"
    metadata: object = field(default_factory=lambda: SimpleNamespace(text_as_html=None))

    def __str__(self):
        return self.text


def _fallback_partition(path: Path) -> list[_FallbackElement]:
    """Recover readable blocks when Unstructured's remote tokenizer fails."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(path.read_text(encoding="utf-8", errors="replace"), "html.parser")
    for node in soup(["script", "style", "noscript", "ix:header"]):
        node.decompose()
    elements = []
    body = soup.body or soup
    for node in body.find_all(["table", "p", "h1", "h2", "h3", "h4", "h5", "h6", "li"]):
        if node.name == "table":
            html = str(node)
            rows = []
            for row in node.find_all("tr"):
                cells = [
                    cell.get_text(" ", strip=True)
                    for cell in row.find_all(["th", "td"], recursive=False)
                ]
                if cells:
                    rows.append(" | ".join(cells))
            text = "\n".join(rows) or node.get_text(" ", strip=True)
            elements.append(_FallbackElement(text, "table", SimpleNamespace(text_as_html=html)))
        else:
            if node.find_parent("table"):
                continue
            text = node.get_text(" ", strip=True)
            if text:
                elements.append(_FallbackElement(text))
    if not elements:
        text = body.get_text("\n", strip=True)
        if text:
            elements.append(_FallbackElement(text))
    return elements


class _FilingHeaderParser(HTMLParser):
    """Extract selected Inline XBRL DEI tags without parsing filing tables."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.values: dict[str, list[str]] = {}
        self._active_name: str | None = None
        self._active_parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        name = attributes.get("name", "")
        if tag.lower().endswith("nonnumeric") and name.startswith("dei:"):
            self._active_name = name.split(":", 1)[1]
            self._active_parts = []

    def handle_data(self, data):
        if self._active_name:
            self._active_parts.append(data)

    def handle_endtag(self, tag):
        if self._active_name and tag.lower().endswith("nonnumeric"):
            value = "".join(self._active_parts).strip()
            if value:
                self.values.setdefault(self._active_name, []).append(value)
            self._active_name = None
            self._active_parts = []


def _first(values: dict[str, list[str]], *keys: str) -> str | None:
    for key in keys:
        matches = values.get(key)
        if matches:
            return matches[0]
    return None


def _filing_header(path: Path) -> dict:
    parser = _FilingHeaderParser()
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    values = parser.values
    cik = _first(values, "EntityCentralIndexKey")
    fiscal_year = _first(values, "DocumentFiscalYearFocus")
    fiscal_period = _first(values, "DocumentFiscalPeriodFocus")
    report_period_end = _first(values, "DocumentPeriodEndDate")
    amendment = _first(values, "AmendmentFlag")
    accession = _first(values, "AccessionNumber")
    return {
        "cik": str(int(cik)) if cik and cik.isdigit() else None,
        "fiscal_year": int(fiscal_year) if fiscal_year and fiscal_year.isdigit() else None,
        "fiscal_period": fiscal_period.upper() if fiscal_period else None,
        "report_period_end": report_period_end,
        "accession_number": accession,
        "amendment_flag": amendment.lower() == "true" if amendment else None,
    }


@dataclass
class RawDocument:
    text: str
    element_type: str
    metadata: dict = field(
        default_factory=dict
    )  # ticker, fiscal_year, doc_type, page_number, source_url, ...


class SECFilingLoader:
    """
    Loads a single SEC filing HTML file (10-K or 10-Q) and returns a list
    of RawDocument objects — one per meaningful element (heading, paragraph,
    or table) found in the filing.
    """

    MIN_TEXT_LENGTH = 20  # skip elements shorter than this (nav junk, stray tags)
    MAX_UNSTRUCTURED_FILE_BYTES = 8 * 1024 * 1024
    # Matches SEC filing section headers like:
    # "Item 1A. Risk Factors", "Item 7.", "ITEM 8. FINANCIAL STATEMENTS"
    SECTION_PATTERN = re.compile(r"^\s*item\s+(\d+[a-z]?)\.?\s*(.*)$", re.IGNORECASE)

    def load(self, path: str) -> list[RawDocument]:
        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"Filing not found: {file_path}")

        ticker, doc_type, filing_date = self._parse_filename(file_path.name)
        source_bytes = file_path.read_bytes()
        source_metadata = {
            "source_file": file_path.name,
            "source_path": str(file_path),
            "ticker": ticker,
            "doc_type": doc_type,
            "filing_date": filing_date,
            "source_checksum": sha256(source_bytes).hexdigest(),
            "parser_version": PARSER_VERSION,
            **_filing_header(file_path),
        }
        use_html_fallback = file_path.stat().st_size > self.MAX_UNSTRUCTURED_FILE_BYTES
        fallback_reason = None
        if use_html_fallback:
            fallback_reason = "source_exceeds_unstructured_size_limit"
            elements = _fallback_partition(file_path)
        else:
            try:
                # Materialize inside the guard because some Unstructured versions
                # yield lazily and raise tokenizer errors only during iteration.
                elements = list(partition_html(filename=str(file_path)))
            except Exception:  # noqa: BLE001 - Unstructured/tokenizer failures use HTML fallback.
                fallback_reason = "unstructured_partition_failed_used_html_fallback"
                elements = _fallback_partition(file_path)
        if fallback_reason:
            source_metadata["extraction_warning"] = fallback_reason

        docs: list[RawDocument] = []
        current_section = "unknown"

        for element in elements:
            text = str(element).strip()

            # Check for a section header BEFORE the length filter — headers
            # like "Item 1A." can be short and would otherwise get dropped.
            detected_section = self._detect_section(text)
            if detected_section:
                current_section = detected_section

            if len(text) < self.MIN_TEXT_LENGTH:
                continue

            element_type = (
                "table"
                if isinstance(element, Table) or getattr(element, "element_type", None) == "table"
                else "prose"
            )
            metadata = {**source_metadata, "section": current_section}
            if element_type == "table":
                table_html = getattr(getattr(element, "metadata", None), "text_as_html", None)
                if table_html:
                    metadata["table_html"] = table_html
                if isinstance(element, _FallbackElement):
                    metadata["extraction_warning"] = (
                        "unstructured_partition_failed_used_html_fallback"
                    )

            docs.append(
                RawDocument(
                    text=text,
                    element_type=element_type,
                    metadata=metadata,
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
