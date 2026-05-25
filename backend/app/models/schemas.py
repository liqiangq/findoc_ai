from datetime import datetime

from pydantic import BaseModel, Field


class Citation(BaseModel):
    document_id: str
    document_name: str
    page_number: int
    chunk_index: int
    snippet: str
    score: float = Field(ge=0.0)


class DocumentSummary(BaseModel):
    document_id: str
    document_name: str
    chunk_count: int
    uploaded_at: datetime


class DocumentIngestResponse(BaseModel):
    documents: list[DocumentSummary]


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1_000)
    top_k: int = Field(default=5, ge=1, le=10)


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
