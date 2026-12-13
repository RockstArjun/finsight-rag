from finsight.ingestion import loaders
from finsight.ingestion.loaders import SECFilingLoader


def test_loader_extracts_dei_filing_metadata_and_sections(tmp_path, monkeypatch):
    path = tmp_path / "AAPL_10-K_2024-11-01.html"
    path.write_text(
        """<html><ix:nonNumeric name="dei:EntityCentralIndexKey">0000320193</ix:nonNumeric>
        <ix:nonNumeric name="dei:DocumentFiscalYearFocus">2024</ix:nonNumeric>
        <ix:nonNumeric name="dei:DocumentFiscalPeriodFocus">FY</ix:nonNumeric>
        <ix:nonNumeric name="dei:DocumentPeriodEndDate">2024-09-28</ix:nonNumeric>
        <ix:nonNumeric name="dei:AmendmentFlag">FALSE</ix:nonNumeric></html>"""
    )
    monkeypatch.setattr(
        loaders,
        "partition_html",
        lambda filename: [
            "Item 1A. Risk Factors",
            "The company depends on critical suppliers and manufacturing partners.",
        ],
    )

    docs = SECFilingLoader().load(str(path))

    assert len(docs) == 2
    assert docs[0].metadata["cik"] == "320193"
    assert docs[0].metadata["fiscal_year"] == 2024
    assert docs[0].metadata["fiscal_period"] == "FY"
    assert docs[0].metadata["report_period_end"] == "2024-09-28"
    assert docs[0].metadata["amendment_flag"] is False
    assert docs[0].metadata["source_checksum"]
    assert docs[0].metadata["parser_version"] == "sec-html-v3"
    assert docs[1].metadata["section"] == "Item 1A - Risk Factors"


def test_loader_handles_missing_header_tags_and_unknown_filename(tmp_path, monkeypatch):
    path = tmp_path / "filing.html"
    path.write_text("<html><body>header is missing</body></html>")
    monkeypatch.setattr(
        loaders, "partition_html", lambda filename: ["A filing statement with enough text."]
    )

    docs = SECFilingLoader().load(str(path))

    assert docs[0].metadata["ticker"] == "unknown"
    assert docs[0].metadata["fiscal_year"] is None
    assert docs[0].metadata["section"] == "unknown"


def test_section_parser_normalizes_sec_item_heading():
    assert SECFilingLoader._detect_section("ITEM 7. MANAGEMENT'S DISCUSSION") == (
        "Item 7 - MANAGEMENT'S DISCUSSION"
    )


def test_loader_falls_back_to_html_tables_when_partitioning_fails(tmp_path, monkeypatch):
    path = tmp_path / "JPM_10-K_2024-02-16.html"
    path.write_text(
        "<html><body><h2>Item 7. Results</h2><p>Annual financial discussion text is long enough.</p>"
        "<table><tr><th>Revenue</th><th>2024</th></tr><tr><td>Net sales</td><td>10</td></tr></table></body></html>"
    )

    def fail_partition(filename):
        raise RuntimeError("tokenizer unavailable")

    monkeypatch.setattr(loaders, "partition_html", fail_partition)
    docs = SECFilingLoader().load(str(path))
    tables = [doc for doc in docs if doc.element_type == "table"]
    assert tables
    assert "Revenue" in tables[0].text and "Net sales" in tables[0].text
    assert "unstructured_partition_failed" in tables[0].metadata["extraction_warning"]
    assert "<table" in tables[0].metadata["table_html"]


def test_loader_falls_back_when_partition_iterator_fails_lazily(tmp_path, monkeypatch):
    path = tmp_path / "JPM_10-K_2024-02-16.html"
    path.write_text(
        "<html><body><p>JPMorgan disclosed annual revenue and credit risk.</p></body></html>"
    )

    def fail_while_iterating(filename):
        yield "initial element"
        raise RuntimeError("tokenizer endpoint disconnected during iteration")

    monkeypatch.setattr(loaders, "partition_html", fail_while_iterating)
    docs = SECFilingLoader().load(str(path))

    assert docs
    assert any("JPMorgan" in doc.text for doc in docs)


def test_loader_uses_html_path_for_large_sec_filings(tmp_path, monkeypatch):
    path = tmp_path / "JPM_10-K_2024-02-16.html"
    path.write_text(
        "<html><body><h2>Item 7. Results</h2>"
        "<p>JPMorgan reported annual revenue and risk disclosures.</p></body></html>"
    )
    monkeypatch.setattr(SECFilingLoader, "MAX_UNSTRUCTURED_FILE_BYTES", 10)
    monkeypatch.setattr(
        loaders,
        "partition_html",
        lambda filename: (_ for _ in ()).throw(AssertionError("must not call Unstructured")),
    )

    docs = SECFilingLoader().load(str(path))

    assert docs
    assert all(
        doc.metadata["extraction_warning"] == "source_exceeds_unstructured_size_limit"
        for doc in docs
    )
