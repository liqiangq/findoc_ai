"""Tests for the Chroma-backed VectorStore (offline hash embedder)."""

from app.services.document_processor import DocumentChunk
from app.services.vector_store import SearchResult, VectorStore, _snippet


def test_collection_name_includes_embedding_provider(vector_store) -> None:
    assert vector_store.collection.name == "insurance_documents_hash"


def test_search_on_empty_store_returns_no_results(vector_store) -> None:
    assert vector_store.search("anything", top_k=5) == []


def test_add_and_search_returns_relevant_chunk(vector_store, sample_chunks) -> None:
    vector_store.add_document_chunks("doc-1", "policy.pdf", sample_chunks)

    results = vector_store.search("what is the excess amount", top_k=2)

    assert results
    assert all(isinstance(result, SearchResult) for result in results)
    top = results[0]
    assert "excess" in top.text.lower()
    assert top.citation.document_id == "doc-1"
    assert top.citation.document_name == "policy.pdf"
    assert top.citation.page_number == 1
    assert 0.0 <= top.citation.score <= 1.0


def test_search_respects_top_k(vector_store) -> None:
    chunks = [
        DocumentChunk(text=f"clause number {n} about cover and excess", page_number=1, chunk_index=n)
        for n in range(6)
    ]
    vector_store.add_document_chunks("doc-2", "wording.pdf", chunks)

    results = vector_store.search("excess cover clause", top_k=3)

    assert len(results) == 3


def test_add_document_chunks_ignores_empty_list(vector_store) -> None:
    vector_store.add_document_chunks("doc-3", "empty.pdf", [])

    assert vector_store.collection.count() == 0


def test_upsert_is_idempotent_on_same_ids(vector_store, sample_chunks) -> None:
    vector_store.add_document_chunks("doc-4", "policy.pdf", sample_chunks)
    vector_store.add_document_chunks("doc-4", "policy.pdf", sample_chunks)

    # Re-ingesting the same document id + chunk indices must not duplicate rows.
    assert vector_store.collection.count() == len(sample_chunks)


def test_search_results_carry_snippets(vector_store, sample_chunks) -> None:
    vector_store.add_document_chunks("doc-5", "policy.pdf", sample_chunks)

    results = vector_store.search("pre-existing conditions", top_k=2)

    assert results
    assert all(result.citation.snippet for result in results)


def test_snippet_truncates_long_text() -> None:
    long_text = "word " * 200
    snippet = _snippet(long_text, limit=80)

    assert len(snippet) <= 80
    assert snippet.endswith("...")


def test_snippet_keeps_short_text_intact() -> None:
    assert _snippet("short passage", limit=80) == "short passage"
