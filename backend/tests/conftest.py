"""Shared pytest fixtures for the InsureDoc AI backend tests.

Every fixture isolates state under a per-test temporary directory so the
suite never touches the real ``backend/storage`` folder and tests can run
in any order without leaking documents between each other.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.core.config import Settings
from app.services.document_processor import DocumentChunk, PageText
from app.services.embeddings import Embedder
from app.services.vector_store import VectorStore


@pytest.fixture
def storage_dir(tmp_path: Path) -> Path:
    """An isolated storage root for one test."""
    root = tmp_path / "storage"
    (root / "uploads").mkdir(parents=True)
    (root / "chroma").mkdir(parents=True)
    return root


@pytest.fixture
def settings(storage_dir: Path) -> Settings:
    """Offline settings (no API key) pointed at the temp storage dir."""
    return Settings(
        _env_file=None,
        storage_dir=storage_dir,
        upload_dir=storage_dir / "uploads",
        chroma_dir=storage_dir / "chroma",
        manifest_path=storage_dir / "documents.json",
        openai_api_key=None,
        openai_base_url=None,
    )


@pytest.fixture
def embedder(settings: Settings) -> Embedder:
    return Embedder(settings)


@pytest.fixture
def vector_store(settings: Settings, embedder: Embedder) -> VectorStore:
    return VectorStore(str(settings.chroma_dir), embedder)


@pytest.fixture
def sample_pages() -> list[PageText]:
    return [
        PageText(
            page_number=1,
            text=(
                "This travel insurance policy covers medical expenses, trip "
                "cancellation, and lost baggage. The standard excess is 150 "
                "dollars per claim."
            ),
        ),
        PageText(
            page_number=2,
            text=(
                "Exclusions: pre-existing medical conditions are not covered "
                "unless declared and approved. Extreme sports require an "
                "additional add-on. Claims must be lodged within 30 days."
            ),
        ),
    ]


@pytest.fixture
def sample_chunks() -> list[DocumentChunk]:
    return [
        DocumentChunk(
            text="The standard excess is 150 dollars per claim.",
            page_number=1,
            chunk_index=0,
        ),
        DocumentChunk(
            text="Pre-existing medical conditions are not covered unless declared.",
            page_number=2,
            chunk_index=1,
        ),
    ]


@pytest.fixture
def text_document(storage_dir: Path) -> Path:
    """A small .txt insurance document on disk."""
    path = storage_dir / "uploads" / "policy.txt"
    path.write_text(
        "Home insurance policy. Accidental damage is included as standard. "
        "The cancellation cooling-off period is 14 days.",
        encoding="utf-8",
    )
    return path


@pytest.fixture
def pdf_document(storage_dir: Path) -> Path:
    """A small two-page PDF generated with PyMuPDF, or skip if unavailable."""
    fitz = pytest.importorskip("fitz")
    path = storage_dir / "uploads" / "policy.pdf"
    document = fitz.open()
    page_one = document.new_page()
    page_one.insert_text(
        (72, 72),
        "Page one: this car insurance policy covers third party damage.",
    )
    page_two = document.new_page()
    page_two.insert_text(
        (72, 72),
        "Page two: the excess payable on each claim is 400 dollars.",
    )
    document.save(path)
    document.close()
    return path
