"""Tests for the hash fallback embedder and the OpenAI-backed Embedder."""

from types import SimpleNamespace

import pytest

from app.core.config import Settings
from app.services.embeddings import (
    Embedder,
    EmbeddingError,
    embed_text,
    hash_embed,
    tokenize,
)


# -- hash_embed ------------------------------------------------------


def test_tokenize_lowercases_and_filters() -> None:
    assert tokenize("Hello, WORLD! 123 a") == ["hello", "world"]


def test_hash_embed_is_deterministic() -> None:
    first = hash_embed("insurance excess and exclusions", 128)
    second = hash_embed("insurance excess and exclusions", 128)

    assert first == second


def test_hash_embed_has_requested_dimensions() -> None:
    assert len(hash_embed("policy wording", 256)) == 256
    assert len(hash_embed("policy wording", 384)) == 384


def test_hash_embed_is_unit_normalised() -> None:
    vector = hash_embed("travel insurance medical cover", 384)
    norm = sum(value * value for value in vector) ** 0.5

    assert norm == pytest.approx(1.0, abs=1e-6)


def test_hash_embed_empty_text_returns_zero_vector() -> None:
    vector = hash_embed("   ", 64)

    assert vector == [0.0] * 64


def test_hash_embed_distinguishes_different_text() -> None:
    a = hash_embed("flood damage is covered", 384)
    b = hash_embed("flood damage is excluded", 384)

    assert a != b


def test_embed_text_alias_matches_hash_embed() -> None:
    assert embed_text("alias check", 128) == hash_embed("alias check", 128)


# -- Embedder (offline / hash provider) ------------------------------


def test_embedder_uses_hash_provider_without_api_key() -> None:
    embedder = Embedder(Settings(_env_file=None))

    assert embedder.provider == "hash"
    vectors = embedder.embed_documents(["one", "two"])
    assert len(vectors) == 2
    assert all(len(vector) == 384 for vector in vectors)


def test_embedder_embed_query_returns_single_vector() -> None:
    embedder = Embedder(Settings(_env_file=None))

    vector = embedder.embed_query("what is the excess")
    assert len(vector) == 384


def test_embedder_embed_documents_empty_list() -> None:
    embedder = Embedder(Settings(_env_file=None))

    assert embedder.embed_documents([]) == []


# -- Embedder (OpenAI provider, mocked) ------------------------------


class _FakeEmbeddings:
    def __init__(self, recorder: dict) -> None:
        self._recorder = recorder

    def create(self, *, model, input, dimensions):  # noqa: A002 - mirrors SDK
        self._recorder["model"] = model
        self._recorder["input"] = input
        self._recorder["dimensions"] = dimensions
        data = [SimpleNamespace(embedding=[0.1] * dimensions) for _ in input]
        return SimpleNamespace(data=data)


class _FakeOpenAI:
    last_kwargs: dict = {}

    def __init__(self, **kwargs) -> None:
        _FakeOpenAI.last_kwargs = kwargs
        self.recorder: dict = {}
        self.embeddings = _FakeEmbeddings(self.recorder)


def test_embedder_uses_openai_when_key_present(monkeypatch) -> None:
    import app.services.embeddings as embeddings_module

    monkeypatch.setattr(embeddings_module, "OpenAI", _FakeOpenAI, raising=False)
    # The Embedder imports OpenAI lazily inside _openai_client, so patch the
    # symbol the import resolves to.
    import openai

    monkeypatch.setattr(openai, "OpenAI", _FakeOpenAI)

    settings = Settings(
        _env_file=None,
        openai_api_key="sk-test",
        openai_base_url="https://openrouter.ai/api/v1",
        embedding_dimensions=384,
    )
    embedder = Embedder(settings)
    assert embedder.provider == "openai"

    vectors = embedder.embed_documents(["chunk a", "chunk b"])

    assert len(vectors) == 2
    assert all(len(vector) == 384 for vector in vectors)
    assert _FakeOpenAI.last_kwargs == {
        "api_key": "sk-test",
        "base_url": "https://openrouter.ai/api/v1",
    }


def test_embedder_raises_embedding_error_on_openai_failure(monkeypatch) -> None:
    import openai

    class _BoomOpenAI:
        def __init__(self, **kwargs) -> None:
            self.embeddings = self

        def create(self, **kwargs):
            raise RuntimeError("network down")

    monkeypatch.setattr(openai, "OpenAI", _BoomOpenAI)

    embedder = Embedder(Settings(_env_file=None, openai_api_key="sk-test"))

    with pytest.raises(EmbeddingError, match="OpenAI embedding request failed"):
        embedder.embed_documents(["text"])


def test_embedder_raises_when_vector_count_mismatches(monkeypatch) -> None:
    import openai

    class _ShortOpenAI:
        def __init__(self, **kwargs) -> None:
            self.embeddings = self

        def create(self, *, model, input, dimensions):
            return SimpleNamespace(data=[SimpleNamespace(embedding=[0.0] * dimensions)])

    monkeypatch.setattr(openai, "OpenAI", _ShortOpenAI)

    embedder = Embedder(Settings(_env_file=None, openai_api_key="sk-test"))

    with pytest.raises(EmbeddingError, match="unexpected number"):
        embedder.embed_documents(["a", "b", "c"])
