"""Offline behavior tests for filing prose and table chunking."""

from copy import deepcopy
from uuid import UUID

from finsight.ingestion.chunkers import ProseChunker, TableChunker
from finsight.ingestion.loaders import RawDocument


def raw(
    text: str,
    *,
    kind: str = "prose",
    section: str = "Item 1",
    source: str = "AAPL_10-K_2024-11-01.html",
) -> RawDocument:
    return RawDocument(
        text=text,
        element_type=kind,
        metadata={
            "source_file": source,
            "ticker": source.split("_")[0],
            "doc_type": "10-K",
            "filing_date": "2024-11-01",
            "section": section,
        },
    )


def test_prose_chunk_ids_are_stable_and_source_specific():
    docs = [raw("The company reports annual revenue of 100 million dollars.")]

    first = ProseChunker().split(docs)
    second = ProseChunker().split(docs)
    other_source = ProseChunker().split(
        [
            raw(
                "The company reports annual revenue of 100 million dollars.",
                source="MSFT_10-K_2024-11-01.html",
            )
        ]
    )

    assert [chunk["chunk_id"] for chunk in first] == [chunk["chunk_id"] for chunk in second]
    UUID(first[0]["chunk_id"])
    assert first[0]["chunk_id"] != other_source[0]["chunk_id"]


def test_prose_chunk_id_changes_when_content_or_configuration_changes():
    original = ProseChunker(max_tokens=100, overlap_tokens=10).split(
        [raw("Revenue was 100 million dollars.")]
    )
    changed_text = ProseChunker(max_tokens=100, overlap_tokens=10).split(
        [raw("Revenue was 101 million dollars.")]
    )
    changed_config = ProseChunker(max_tokens=90, overlap_tokens=10).split(
        [raw("Revenue was 100 million dollars.")]
    )

    assert original[0]["chunk_id"] != changed_text[0]["chunk_id"]
    assert original[0]["chunk_id"] != changed_config[0]["chunk_id"]


def test_prose_duplicate_elements_at_distinct_positions_have_distinct_ids():
    chunks = ProseChunker(max_tokens=4, overlap_tokens=0).split(
        [raw("Revenue increased significantly."), raw("Revenue increased significantly.")]
    )

    assert len(chunks) == 2
    assert chunks[0]["chunk_id"] != chunks[1]["chunk_id"]


def test_prose_chunk_copies_source_metadata():
    source = raw("Revenue increased significantly.")
    original_metadata = deepcopy(source.metadata)

    chunk = ProseChunker().split([source])[0]
    chunk["metadata"]["section"] = "Changed"

    assert source.metadata == original_metadata


def test_prose_chunks_do_not_cross_section_boundaries_or_overlap_sections():
    docs = [
        raw("Business overview describes products and services.", section="Item 1 - Business"),
        raw("The business operates in several markets.", section="Item 1 - Business"),
        raw("Risk factors include competition and regulation.", section="Item 1A - Risk Factors"),
    ]

    chunks = ProseChunker(max_tokens=12, overlap_tokens=4).split(docs)

    assert {chunk["metadata"]["section"] for chunk in chunks} == {
        "Item 1 - Business",
        "Item 1A - Risk Factors",
    }
    assert all(
        ("Risk factors" in chunk["text"])
        == (chunk["metadata"]["section"] == "Item 1A - Risk Factors")
        for chunk in chunks
    )


def test_oversized_prose_element_is_split_without_losing_text_or_section():
    text = " ".join(["financial"] * 40)
    chunks = ProseChunker(max_tokens=5, overlap_tokens=1).split(
        [raw("Short introductory statement."), raw(text, section="Item 7 - MD&A")]
    )

    parts = [chunk for chunk in chunks if chunk["metadata"]["section"] == "Item 7 - MD&A"]
    assert len(parts) > 1
    assert "".join(chunk["text"] for chunk in parts) == text
    assert all(chunk["token_count"] <= 5 for chunk in parts)
    assert all(chunk["metadata"]["oversized_element_parts"] == len(parts) for chunk in parts)


def test_large_markdown_table_splits_on_rows_and_repeats_column_header(monkeypatch):
    from finsight.ingestion.chunkers import TableChunker

    chunker = TableChunker()
    chunker.MAX_TABLE_TOKENS = 24
    table = "\n".join(
        ["| Metric | 2024 |", "| --- | --- |"]
        + [f"| Revenue {index} | {index * 10} |" for index in range(12)]
    )
    doc = RawDocument(
        text=table,
        element_type="table",
        metadata={"ticker": "AAPL", "section": "Item 8"},
    )

    chunks = chunker.split([doc])

    assert len(chunks) > 1
    assert all(
        chunk["text"].splitlines()[:2] == ["| Metric | 2024 |", "| --- | --- |"] for chunk in chunks
    )
    assert all(chunk["metadata"]["table_parts"] == len(chunks) for chunk in chunks)
    assert [row for chunk in chunks for row in chunk["text"].splitlines()[2:]] == [
        f"| Revenue {index} | {index * 10} |" for index in range(12)
    ]


def test_empty_or_non_prose_input_returns_no_prose_chunks():
    assert ProseChunker().split([]) == []
    assert (
        ProseChunker().split([raw("A sufficiently long table serialization.", kind="table")]) == []
    )


def test_table_chunk_ids_are_stable_and_source_specific():
    table = raw("  Revenue   |   100  \n\n", kind="table")
    table.metadata["table_html"] = (
        "<table><tr><th>Metric</th><th>FY24</th></tr><tr><td>Revenue</td><td>100</td></tr></table>"
    )
    docs = [table]

    first = TableChunker().split(docs)[0]
    second = TableChunker().split(docs)[0]
    other_source = TableChunker().split(
        [raw("  Revenue   |   100  \n\n", kind="table", source="MSFT_10-K_2024-11-01.html")]
    )[0]

    assert first["chunk_id"] == second["chunk_id"]
    assert first["chunk_id"] != other_source["chunk_id"]
    assert first["text"] == "| Metric | FY24 |\n| --- | --- |\n| Revenue | 100 |"
    assert first["metadata"]["source_file"] == docs[0].metadata["source_file"]
    assert first["metadata"]["chunker_version"]
    assert "table_html" not in first["metadata"]
    assert first["metadata"] is not docs[0].metadata


def test_table_falls_back_to_text_and_records_extraction_warning():
    chunk = TableChunker().split([raw("Revenue | 100", kind="table")])[0]

    assert chunk["text"] == "Revenue | 100"
    assert "structured table HTML unavailable" in chunk["metadata"]["extraction_warning"]


def test_table_chunk_id_changes_when_cleaned_content_changes():
    first = TableChunker().split([raw("Revenue | 100", kind="table")])[0]
    changed = TableChunker().split([raw("Revenue | 101", kind="table")])[0]

    assert first["chunk_id"] != changed["chunk_id"]
