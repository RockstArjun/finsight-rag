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


def test_oversized_prose_element_is_preserved_with_its_own_section():
    text = " ".join(["financial"] * 40)
    chunks = ProseChunker(max_tokens=5, overlap_tokens=1).split(
        [raw("Short introductory statement."), raw(text, section="Item 7 - MD&A")]
    )

    oversized = next(chunk for chunk in chunks if chunk["metadata"]["section"] == "Item 7 - MD&A")
    assert oversized["text"] == text
    assert oversized["metadata"]["section"] == "Item 7 - MD&A"


def test_empty_or_non_prose_input_returns_no_prose_chunks():
    assert ProseChunker().split([]) == []
    assert (
        ProseChunker().split([raw("A sufficiently long table serialization.", kind="table")]) == []
    )


def test_table_chunk_ids_are_stable_and_source_specific():
    docs = [raw("  Revenue   |   100  \n\n", kind="table")]

    first = TableChunker().split(docs)[0]
    second = TableChunker().split(docs)[0]
    other_source = TableChunker().split(
        [raw("  Revenue   |   100  \n\n", kind="table", source="MSFT_10-K_2024-11-01.html")]
    )[0]

    assert first["chunk_id"] == second["chunk_id"]
    assert first["chunk_id"] != other_source["chunk_id"]
    assert first["text"] == "Revenue | 100"
    assert first["metadata"] == docs[0].metadata
    assert first["metadata"] is not docs[0].metadata


def test_table_chunk_id_changes_when_cleaned_content_changes():
    first = TableChunker().split([raw("Revenue | 100", kind="table")])[0]
    changed = TableChunker().split([raw("Revenue | 101", kind="table")])[0]

    assert first["chunk_id"] != changed["chunk_id"]
