from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]
STORAGE_DIR = BASE_DIR / "storage"


class Settings(BaseSettings):
    app_name: str = "InsureDoc AI"
    environment: str = "local"
    cors_origins: list[str] = ["http://localhost:5173"]

    storage_dir: Path = STORAGE_DIR
    upload_dir: Path = STORAGE_DIR / "uploads"
    chroma_dir: Path = STORAGE_DIR / "chroma"
    manifest_path: Path = STORAGE_DIR / "documents.json"

    openai_api_key: str | None = None
    openai_base_url: str | None = None
    llm_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"

    chunk_size: int = 1_000
    chunk_overlap: int = 180
    embedding_dimensions: int = 384

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("openai_api_key", "openai_base_url", mode="before")
    @classmethod
    def _blank_to_none(cls, value: object) -> object:
        """Treat empty / whitespace-only env values as unset.

        A local ``.env`` typically ships with ``OPENAI_API_KEY=`` so the app
        runs offline out of the box; without this, the empty string would be
        read as a "configured" key.
        """
        if isinstance(value, str) and not value.strip():
            return None
        if isinstance(value, str):
            return value.strip()
        return value

    @property
    def llm_enabled(self) -> bool:
        """True when an OpenAI key is configured for LLM-generated answers."""
        return bool(self.openai_api_key)

    @property
    def embedding_provider(self) -> str:
        """Which embedding backend is active: ``openai`` or ``hash``."""
        return "openai" if self.openai_api_key else "hash"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.chroma_dir.mkdir(parents=True, exist_ok=True)
    settings.manifest_path.parent.mkdir(parents=True, exist_ok=True)
    return settings
