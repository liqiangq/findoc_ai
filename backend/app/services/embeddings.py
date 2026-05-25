"""Text embeddings for retrieval.

Two providers are supported:

* ``openai`` — real semantic embeddings from the OpenAI embedding API.
  Used automatically when ``OPENAI_API_KEY`` is configured.
* ``hash`` — a deterministic, dependency-free hashing embedder that lets
  the whole app run offline. Used when no API key is set.

The active provider is decided once, at construction time, and never
silently switched afterwards: stored document vectors and query vectors
must come from the same space, so a runtime OpenAI failure raises rather
than quietly falling back to incompatible hash vectors.
"""

from __future__ import annotations

import hashlib
import math
import re

from app.core.config import Settings


TOKEN_PATTERN = re.compile(r"[A-Za-z][A-Za-z0-9'-]{1,}")


def tokenize(text: str) -> list[str]:
    return [match.group(0).lower() for match in TOKEN_PATTERN.finditer(text)]


def hash_embed(text: str, dimensions: int) -> list[float]:
    """Deterministic bag-of-words hashing embedding, L2-normalised.

    No model download or network call required, which keeps the offline
    developer experience fast and reproducible.
    """
    vector = [0.0] * dimensions
    tokens = tokenize(text)
    if not tokens:
        return vector

    for token in tokens:
        digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
        bucket = int.from_bytes(digest[:4], "big") % dimensions
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vector[bucket] += sign

    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        return vector
    return [value / norm for value in vector]


# Backwards-compatible alias for the original module-level function.
embed_text = hash_embed


class EmbeddingError(RuntimeError):
    """Raised when the OpenAI embedding backend cannot produce vectors."""


class Embedder:
    """Embeds text using OpenAI when available, else the hash fallback."""

    def __init__(self, settings: Settings) -> None:
        self.dimensions = settings.embedding_dimensions
        self.model = settings.embedding_model
        self.provider = settings.embedding_provider
        self._api_key = settings.openai_api_key
        self._base_url = settings.openai_base_url
        self._client = None

    # -- public API ---------------------------------------------------

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of document chunks."""
        if not texts:
            return []
        if self.provider == "openai":
            return self._embed_openai(texts)
        return [hash_embed(text, self.dimensions) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        """Embed a single search query."""
        return self.embed_documents([text])[0]

    # -- openai backend ----------------------------------------------

    def _openai_client(self):
        if self._client is None:
            try:
                from openai import OpenAI
            except ImportError as exc:  # pragma: no cover - dependency guard
                raise EmbeddingError(
                    "The openai package is required for OpenAI embeddings."
                ) from exc
            kwargs: dict[str, object] = {"api_key": self._api_key}
            if self._base_url:
                kwargs["base_url"] = self._base_url
            self._client = OpenAI(**kwargs)
        return self._client

    def _embed_openai(self, texts: list[str]) -> list[list[float]]:
        client = self._openai_client()
        try:
            response = client.embeddings.create(
                model=self.model,
                input=texts,
                dimensions=self.dimensions,
            )
        except Exception as exc:  # noqa: BLE001 - surface a clean error
            raise EmbeddingError(
                f"OpenAI embedding request failed: {exc.__class__.__name__}"
            ) from exc

        vectors = [item.embedding for item in response.data]
        if len(vectors) != len(texts):
            raise EmbeddingError(
                "OpenAI returned an unexpected number of embedding vectors."
            )
        return vectors
