"""End-to-end API tests via FastAPI's TestClient.

The ``get_settings`` dependency is overridden so every test runs against an
isolated temporary storage directory in fully offline mode.
"""

from __future__ import annotations

import io

import pytest
from fastapi.testclient import TestClient

from app.api.routes import get_settings as routes_get_settings
from app.core.config import get_settings as config_get_settings
from app.main import app


@pytest.fixture
def client(settings):
    """A TestClient wired to the isolated temp-dir settings."""

    def _override() -> object:
        return settings

    # The dependency is referenced through two import paths; override both.
    app.dependency_overrides[routes_get_settings] = _override
    app.dependency_overrides[config_get_settings] = _override
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


# -- health ----------------------------------------------------------


def test_health_ok(client) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# -- documents -------------------------------------------------------


def test_list_documents_empty_initially(client) -> None:
    response = client.get("/api/documents")

    assert response.status_code == 200
    assert response.json() == []


def test_upload_text_document_then_list(client) -> None:
    content = (
        b"Travel insurance policy. The standard excess is 150 dollars per claim. "
        b"Pre-existing conditions are excluded unless declared and approved."
    )
    response = client.post(
        "/api/documents",
        files={"files": ("policy.txt", io.BytesIO(content), "text/plain")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert len(payload["documents"]) == 1
    document = payload["documents"][0]
    assert document["document_name"] == "policy.txt"
    assert document["chunk_count"] >= 1

    listed = client.get("/api/documents").json()
    assert len(listed) == 1
    assert listed[0]["document_id"] == document["document_id"]


def test_upload_multiple_documents(client) -> None:
    files = [
        ("files", ("a.txt", io.BytesIO(b"Home insurance covers accidental damage."), "text/plain")),
        ("files", ("b.md", io.BytesIO(b"# Claims\nLodge a claim within 30 days."), "text/markdown")),
    ]
    response = client.post("/api/documents", files=files)

    assert response.status_code == 200
    assert len(response.json()["documents"]) == 2
    assert len(client.get("/api/documents").json()) == 2


def test_upload_rejects_unsupported_file_type(client) -> None:
    response = client.post(
        "/api/documents",
        files={"files": ("policy.docx", io.BytesIO(b"binary"), "application/octet-stream")},
    )

    assert response.status_code == 400
    assert "not a supported file type" in response.json()["detail"]


def test_upload_rejects_empty_text_document(client) -> None:
    response = client.post(
        "/api/documents",
        files={"files": ("blank.txt", io.BytesIO(b"   \n\n  "), "text/plain")},
    )

    assert response.status_code == 422
    assert "extractable text" in response.json()["detail"]


# -- ask -------------------------------------------------------------


def test_ask_before_upload_returns_not_enough_info(client) -> None:
    response = client.post("/api/ask", json={"question": "What is the excess?"})

    assert response.status_code == 200
    body = response.json()
    assert body["citations"] == []
    assert "could not find enough information" in body["answer"].lower()


def test_ask_after_upload_returns_grounded_answer_with_citations(client) -> None:
    content = (
        b"Travel insurance policy wording. The standard excess is 150 dollars "
        b"per claim. Trip cancellation cover applies after the cooling-off period."
    )
    client.post(
        "/api/documents",
        files={"files": ("policy.txt", io.BytesIO(content), "text/plain")},
    )

    response = client.post(
        "/api/ask",
        json={"question": "What is the standard excess?", "top_k": 3},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["citations"]
    citation = body["citations"][0]
    assert citation["document_name"] == "policy.txt"
    assert citation["page_number"] == 1
    assert 0.0 <= citation["score"] <= 1.0
    assert "150 dollars" in body["answer"]


def test_ask_validates_question_length(client) -> None:
    response = client.post("/api/ask", json={"question": "hi"})

    assert response.status_code == 422


def test_ask_validates_top_k_upper_bound(client) -> None:
    response = client.post(
        "/api/ask",
        json={"question": "What is covered?", "top_k": 50},
    )

    assert response.status_code == 422


def test_ask_defaults_top_k_when_omitted(client) -> None:
    response = client.post("/api/ask", json={"question": "What is covered?"})

    assert response.status_code == 200
