from functools import lru_cache
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "CIVICRESOLVE"
    environment: str = "development"
    debug: bool = False

    @field_validator("debug", mode="before")
    @classmethod
    def _parse_debug(cls, value: object) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "on"}
        return False
    api_v1_prefix: str = "/api/v1"
    frontend_origin: str = "http://localhost:3000"

    # Database
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/civicresolve"

    # Security & JWT
    jwt_secret_key: str = "dev-only-insecure-secret-change-in-prod"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    # Nexus AI Platform (OpenAI-compatible)
    nexus_base_url: str = "https://nexusapi.navigatelabs.ai/v1"
    nexus_api_key: str = ""
    nexus_text_model: str = "nova-micro"
    nexus_vision_model: str = "gemma-4-e2b"
    nexus_audio_model: str = "whisper-1"
    nexus_embedding_model: str = "text-embedding-3-small"
    nexus_tts_model: str = "polly-standard"

    # Storage
    storage_backend: str = "local"
    local_storage_path: str = "./storage"
    max_upload_size_mb: int = 10


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
