"""Tests for grounded answer generation (extractive + LLM-backed)."""

from types import SimpleNamespace

from app.core.config import Settings
from app.models.schemas import Citation
from app.services.answer_service import build_answer
from app.services.vector_store import SearchResult


def _result(text: str, *, name: str, page: int, index: int, score: float) -> SearchResult:
    return SearchResult(
        text=text,
        citation=Citation(
            document_id="doc-1",
            document_name=name,
            page_number=page,
            chunk_index=index,
            snippet=text[:120],
            score=score,
        ),
    )


def _sample_results() -> list[SearchResult]:
    return [
        _result(
            "The standard excess is 150 dollars per claim.",
            name="policy.pdf",
            page=1,
            index=0,
            score=0.91,
        ),
        _result(
            "Pre-existing conditions are excluded unless declared.",
            name="policy.pdf",
            page=2,
            index=1,
            score=0.82,
        ),
    ]


def test_build_answer_with_no_results_says_not_enough_info() -> None:
    settings = Settings(_env_file=None)

    answer = build_answer("What is covered?", [], settings)

    assert "could not find enough information" in answer.lower()


def test_build_answer_offline_is_extractive_and_cites_pages() -> None:
    settings = Settings(_env_file=None)  # no API key -> extractive

    answer = build_answer("What is the excess?", _sample_results(), settings)

    assert "policy.pdf" in answer
    assert "page 1" in answer
    assert "150 dollars" in answer
    assert "Review the cited pages" in answer


def test_build_answer_uses_llm_when_key_present(monkeypatch) -> None:
    import openai

    captured: dict = {}

    class _FakeOpenAI:
        def __init__(self, **kwargs) -> None:
            captured["client_kwargs"] = kwargs
            self.chat = SimpleNamespace(completions=self)

        def create(self, *, model, messages, temperature):
            captured["model"] = model
            captured["messages"] = messages
            message = SimpleNamespace(content="The excess is 150 dollars per claim (page 1).")
            return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    monkeypatch.setattr(openai, "OpenAI", _FakeOpenAI)

    settings = Settings(_env_file=None, openai_api_key="sk-test", llm_model="gpt-4o-mini")
    answer = build_answer("What is the excess?", _sample_results(), settings)

    assert answer == "The excess is 150 dollars per claim (page 1)."
    assert captured["model"] == "gpt-4o-mini"
    assert captured["client_kwargs"] == {"api_key": "sk-test"}
    # The system prompt must forbid giving advice.
    system_message = captured["messages"][0]["content"]
    assert "advice" in system_message.lower()


def test_build_answer_passes_base_url_to_client(monkeypatch) -> None:
    import openai

    captured: dict = {}

    class _FakeOpenAI:
        def __init__(self, **kwargs) -> None:
            captured["client_kwargs"] = kwargs
            self.chat = SimpleNamespace(completions=self)

        def create(self, **kwargs):
            message = SimpleNamespace(content="answer")
            return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    monkeypatch.setattr(openai, "OpenAI", _FakeOpenAI)

    settings = Settings(
        _env_file=None,
        openai_api_key="sk-test",
        openai_base_url="https://openrouter.ai/api/v1",
    )
    build_answer("What is the excess?", _sample_results(), settings)

    assert captured["client_kwargs"] == {
        "api_key": "sk-test",
        "base_url": "https://openrouter.ai/api/v1",
    }


def test_build_answer_falls_back_to_extractive_when_llm_fails(monkeypatch) -> None:
    import openai

    class _BoomOpenAI:
        def __init__(self, **kwargs) -> None:
            self.chat = SimpleNamespace(completions=self)

        def create(self, **kwargs):
            raise RuntimeError("rate limited")

    monkeypatch.setattr(openai, "OpenAI", _BoomOpenAI)

    settings = Settings(_env_file=None, openai_api_key="sk-test")
    answer = build_answer("What is the excess?", _sample_results(), settings)

    # Graceful degradation: the user still gets the cited passages.
    assert "Review the cited pages" in answer
    assert "policy.pdf" in answer
