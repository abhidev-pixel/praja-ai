"""Configuration management for Praja AI backend."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Gemini
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-3.5-flash-lite", alias="GEMINI_MODEL")

    # Embeddings & Vector Store
    embedding_model: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        alias="EMBEDDING_MODEL",
    )
    chroma_db_path: str = Field(
        default=str(BACKEND_DIR / "chroma_db"),
        alias="CHROMA_DB_PATH",
    )
    chroma_collection_name: str = Field(
        default="praja_legal_sections",
        alias="CHROMA_COLLECTION_NAME",
    )

    # Retrieval
    top_k_results: int = Field(default=5, ge=1, le=20, alias="TOP_K_RESULTS")
    similarity_threshold: float = Field(
        default=0.35, ge=0.0, le=1.0, alias="SIMILARITY_THRESHOLD"
    )

    # Security & Rate Limiting
    allowed_origins: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000",
        alias="ALLOWED_ORIGINS",
    )
    rate_limit_requests: int = Field(default=30, ge=1, alias="RATE_LIMIT_REQUESTS")
    rate_limit_window_seconds: int = Field(
        default=60, ge=1, alias="RATE_LIMIT_WINDOW_SECONDS"
    )
    max_request_bytes: int = Field(default=16384, ge=1024, alias="MAX_REQUEST_BYTES")
    max_question_length: int = Field(default=1000, ge=50, alias="MAX_QUESTION_LENGTH")

    # Runtime
    app_env: str = Field(default="development", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    @property
    def cors_origins(self) -> List[str]:
        return [
            origin.strip()
            for origin in self.allowed_origins.split(",")
            if origin.strip()
        ]

    @property
    def resolved_chroma_path(self) -> Path:
        p = Path(self.chroma_db_path)
        if not p.is_absolute():
            p = (BACKEND_DIR / p).resolve()
        return p


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
