from dataclasses import dataclass

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.models.schemas import Citation
from app.services.document_processor import DocumentChunk
from app.services.embeddings import Embedder


COLLECTION_NAME = "insurance_documents"


@dataclass(frozen=True)
class SearchResult:
    text: str
    citation: Citation


class VectorStore:
    def __init__(self, persist_dir: str, embedder: Embedder) -> None:
        self.embedder = embedder
        self.client = chromadb.PersistentClient(
            path=persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        # Keep one collection per embedding provider. OpenAI and the
        # hash fallback live in different vector spaces, so they must
        # never share a collection.
        self.collection = self.client.get_or_create_collection(
            name=f"{COLLECTION_NAME}_{embedder.provider}",
            metadata={"hnsw:space": "cosine"},
        )

    def add_document_chunks(
        self,
        document_id: str,
        document_name: str,
        chunks: list[DocumentChunk],
    ) -> None:
        if not chunks:
            return

        ids = [f"{document_id}:{chunk.chunk_index}" for chunk in chunks]
        embeddings = self.embedder.embed_documents([chunk.text for chunk in chunks])
        metadatas = [
            {
                "document_id": document_id,
                "document_name": document_name,
                "page_number": chunk.page_number,
                "chunk_index": chunk.chunk_index,
            }
            for chunk in chunks
        ]
        documents = [chunk.text for chunk in chunks]

        self.collection.upsert(
            ids=ids,
            embeddings=embeddings,
            metadatas=metadatas,
            documents=documents,
        )

    def search(self, question: str, top_k: int) -> list[SearchResult]:
        if self.collection.count() == 0:
            return []
        result = self.collection.query(
            query_embeddings=[self.embedder.embed_query(question)],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )

        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        results: list[SearchResult] = []
        for document, metadata, distance in zip(documents, metadatas, distances, strict=False):
            score = max(0.0, 1.0 - float(distance))
            results.append(
                SearchResult(
                    text=document,
                    citation=Citation(
                        document_id=str(metadata["document_id"]),
                        document_name=str(metadata["document_name"]),
                        page_number=int(metadata["page_number"]),
                        chunk_index=int(metadata["chunk_index"]),
                        snippet=_snippet(document),
                        score=round(score, 4),
                    ),
                )
            )
        return results


def _snippet(text: str, limit: int = 320) -> str:
    compact = " ".join(text.split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3].rstrip() + "..."
