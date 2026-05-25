"""Tests for the JSON document manifest."""

from datetime import datetime

from app.models.schemas import DocumentSummary
from app.services.manifest import DocumentManifest, build_document_summary


def test_list_returns_empty_when_manifest_missing(settings) -> None:
    manifest = DocumentManifest(settings.manifest_path)

    assert manifest.list() == []


def test_build_document_summary_sets_fields() -> None:
    summary = build_document_summary("doc-1", "policy.pdf", 12)

    assert summary.document_id == "doc-1"
    assert summary.document_name == "policy.pdf"
    assert summary.chunk_count == 12
    assert isinstance(summary.uploaded_at, datetime)


def test_upsert_persists_and_reads_back(settings) -> None:
    manifest = DocumentManifest(settings.manifest_path)
    summary = build_document_summary("doc-1", "policy.pdf", 5)

    manifest.upsert(summary)

    reloaded = DocumentManifest(settings.manifest_path).list()
    assert len(reloaded) == 1
    assert reloaded[0].document_id == "doc-1"
    assert reloaded[0].chunk_count == 5


def test_upsert_updates_existing_document(settings) -> None:
    manifest = DocumentManifest(settings.manifest_path)
    manifest.upsert(build_document_summary("doc-1", "policy.pdf", 5))
    manifest.upsert(build_document_summary("doc-1", "policy.pdf", 9))

    documents = manifest.list()
    assert len(documents) == 1
    assert documents[0].chunk_count == 9


def test_upsert_keeps_multiple_documents(settings) -> None:
    manifest = DocumentManifest(settings.manifest_path)
    manifest.upsert(build_document_summary("doc-1", "policy.pdf", 5))
    manifest.upsert(build_document_summary("doc-2", "claims.pdf", 7))

    documents = {doc.document_id: doc for doc in manifest.list()}
    assert set(documents) == {"doc-1", "doc-2"}
    assert documents["doc-2"].document_name == "claims.pdf"


def test_manifest_round_trips_through_model(settings) -> None:
    manifest = DocumentManifest(settings.manifest_path)
    original = build_document_summary("doc-1", "policy.pdf", 3)
    manifest.upsert(original)

    [restored] = manifest.list()
    assert isinstance(restored, DocumentSummary)
    assert restored.model_dump(mode="json") == original.model_dump(mode="json")
