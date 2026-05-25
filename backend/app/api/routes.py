from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.core.config import Settings, get_settings
from app.models.schemas import AskRequest, AskResponse, DocumentIngestResponse, DocumentSummary
from app.services.answer_service import build_answer
from app.services.document_processor import chunk_pages, extract_pages
from app.services.embeddings import Embedder, EmbeddingError
from app.services.manifest import DocumentManifest, build_document_summary
from app.services.vector_store import VectorStore


router = APIRouter(prefix="/api")


def get_manifest(settings: Settings = Depends(get_settings)) -> DocumentManifest:
    return DocumentManifest(settings.manifest_path)


def get_vector_store(settings: Settings = Depends(get_settings)) -> VectorStore:
    return VectorStore(str(settings.chroma_dir), Embedder(settings))


@router.get("/documents", response_model=list[DocumentSummary])
def list_documents(manifest: DocumentManifest = Depends(get_manifest)) -> list[DocumentSummary]:
    return manifest.list()


@router.post("/documents", response_model=DocumentIngestResponse)
async def upload_documents(
    files: list[UploadFile] = File(...),
    settings: Settings = Depends(get_settings),
    manifest: DocumentManifest = Depends(get_manifest),
    vector_store: VectorStore = Depends(get_vector_store),
) -> DocumentIngestResponse:
    if not files:
        raise HTTPException(status_code=400, detail="Upload at least one document.")

    uploaded_documents: list[DocumentSummary] = []
    for file in files:
        original_name = Path(file.filename or "document").name
        suffix = Path(original_name).suffix.lower()
        if suffix not in {".pdf", ".txt", ".md"}:
            raise HTTPException(status_code=400, detail=f"{original_name} is not a supported file type.")

        document_id = str(uuid4())
        saved_path = settings.upload_dir / f"{document_id}{suffix}"
        saved_path.write_bytes(await file.read())

        try:
            pages = extract_pages(saved_path)
            chunks = chunk_pages(pages, settings.chunk_size, settings.chunk_overlap)
        except Exception as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        if not chunks:
            raise HTTPException(status_code=422, detail=f"{original_name} did not contain extractable text.")

        try:
            vector_store.add_document_chunks(document_id, original_name, chunks)
        except EmbeddingError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

        summary = build_document_summary(document_id, original_name, len(chunks))
        manifest.upsert(summary)
        uploaded_documents.append(summary)

    return DocumentIngestResponse(documents=uploaded_documents)


@router.post("/ask", response_model=AskResponse)
def ask_question(
    request: AskRequest,
    settings: Settings = Depends(get_settings),
    vector_store: VectorStore = Depends(get_vector_store),
) -> AskResponse:
    try:
        results = vector_store.search(request.question, request.top_k)
    except EmbeddingError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    answer = build_answer(request.question, results, settings)
    return AskResponse(answer=answer, citations=[result.citation for result in results])
