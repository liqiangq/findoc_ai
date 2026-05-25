"""Tests for app.core.config.Settings."""

from app.core.config import Settings


def test_defaults_run_offline() -> None:
    settings = Settings(_env_file=None)

    assert settings.app_name == "InsureDoc AI"
    assert settings.openai_api_key is None
    assert settings.llm_enabled is False
    assert settings.embedding_provider == "hash"
    assert settings.embedding_dimensions == 384
    assert settings.llm_model == "gpt-4o-mini"
    assert settings.embedding_model == "text-embedding-3-small"


def test_blank_api_key_is_treated_as_unset() -> None:
    settings = Settings(_env_file=None, openai_api_key="", openai_base_url="   ")

    assert settings.openai_api_key is None
    assert settings.openai_base_url is None
    assert settings.llm_enabled is False
    assert settings.embedding_provider == "hash"


def test_api_key_enables_openai_provider() -> None:
    settings = Settings(_env_file=None, openai_api_key="sk-test-key")

    assert settings.openai_api_key == "sk-test-key"
    assert settings.llm_enabled is True
    assert settings.embedding_provider == "openai"


def test_api_key_and_base_url_are_trimmed() -> None:
    settings = Settings(
        _env_file=None,
        openai_api_key="  sk-test-key  ",
        openai_base_url="  https://openrouter.ai/api/v1  ",
    )

    assert settings.openai_api_key == "sk-test-key"
    assert settings.openai_base_url == "https://openrouter.ai/api/v1"
