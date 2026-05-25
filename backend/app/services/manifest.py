import json
from datetime import datetime, timezone
from pathlib import Path

from app.models.schemas import DocumentSummary


class DocumentManifest:
    def __init__(self, path: Path) -> None:
        self.path = path

    def list(self) -> list[DocumentSummary]:
        if not self.path.exists():
            return []
        raw_documents = json.loads(self.path.read_text(encoding="utf-8"))
        return [DocumentSummary(**document) for document in raw_documents]

    def upsert(self, document: DocumentSummary) -> None:
        documents = {item.document_id: item for item in self.list()}
        documents[document.document_id] = document
        payload = [item.model_dump(mode="json") for item in documents.values()]
        self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def build_document_summary(
    document_id: str,
    document_name: str,
    chunk_count: int,
) -> DocumentSummary:
    return DocumentSummary(
        document_id=document_id,
        document_name=document_name,
        chunk_count=chunk_count,
        uploaded_at=datetime.now(timezone.utc),
    )
