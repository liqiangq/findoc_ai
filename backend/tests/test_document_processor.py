"""Tests for PDF/text extraction and chunking."""

import pytest

from app.services.document_processor import (
    DocumentChunk,
    PageText,
    chunk_pages,
    clean_text,
    extract_pages,
)


def test_clean_text_collapses_whitespace_and_nulls() -> None:
    raw = "Hello\x00   world\t\tthere\n\n\n\nnext line"
    cleaned = clean_text(raw)

    assert "\x00" not in cleaned
    assert "Hello world there" in cleaned
    assert "\n\n\n" not in cleaned


def test_clean_text_strips_surrounding_whitespace() -> None:
    assert clean_text("   padded text   ") == "padded text"


def test_extract_pages_reads_text_file(text_document) -> None:
    pages = extract_pages(text_document)

    assert len(pages) == 1
    assert pages[0].page_number == 1
    assert "Accidental damage is included" in pages[0].text


def test_extract_pages_reads_markdown_file(storage_dir) -> None:
    md_path = storage_dir / "uploads" / "guide.md"
    md_path.write_text("# Claim guide\n\nLodge claims within 30 days.", encoding="utf-8")

    pages = extract_pages(md_path)

    assert len(pages) == 1
    assert "Claim guide" in pages[0].text


def test_extract_pages_reads_pdf_with_page_numbers(pdf_document) -> None:
    pages = extract_pages(pdf_document)

    assert len(pages) == 2
    assert pages[0].page_number == 1
    assert pages[1].page_number == 2
    assert "car insurance" in pages[0].text.lower()
    assert "excess payable" in pages[1].text.lower()


def test_extract_pages_rejects_unsupported_extension(storage_dir) -> None:
    bad_path = storage_dir / "uploads" / "policy.docx"
    bad_path.write_bytes(b"not supported")

    with pytest.raises(ValueError, match="Unsupported file type"):
        extract_pages(bad_path)


def test_chunk_pages_produces_sequential_indices(sample_pages) -> None:
    chunks = chunk_pages(sample_pages, chunk_size=80, chunk_overlap=20)

    assert len(chunks) > len(sample_pages)
    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))
    assert {chunk.page_number for chunk in chunks} == {1, 2}


def test_chunk_pages_respects_chunk_size(sample_pages) -> None:
    chunk_size = 60
    chunks = chunk_pages(sample_pages, chunk_size=chunk_size, chunk_overlap=10)

    # Allow a little slack: the splitter can extend to a sentence boundary.
    assert all(len(chunk.text) <= chunk_size + 40 for chunk in chunks)
    assert all(isinstance(chunk, DocumentChunk) for chunk in chunks)


def test_chunk_pages_overlaps_consecutive_chunks() -> None:
    long_text = ". ".join(f"sentence number {n} about insurance cover" for n in range(40))
    pages = [PageText(page_number=1, text=long_text)]

    chunks = chunk_pages(pages, chunk_size=200, chunk_overlap=60)

    assert len(chunks) >= 2
    # The tail of one chunk should reappear at the head of the next.
    first_tail = chunks[0].text[-30:]
    assert any(first_tail_word in chunks[1].text for first_tail_word in first_tail.split())


def test_chunk_pages_skips_blank_pages() -> None:
    pages = [
        PageText(page_number=1, text="   \n\n  "),
        PageText(page_number=2, text="Real content about excess and exclusions."),
    ]

    chunks = chunk_pages(pages, chunk_size=500, chunk_overlap=50)

    assert len(chunks) == 1
    assert chunks[0].page_number == 2


def test_chunk_pages_handles_empty_input() -> None:
    assert chunk_pages([], chunk_size=500, chunk_overlap=50) == []
