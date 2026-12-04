from functools import lru_cache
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
    nexus_text_model: str = "gemini-3.1-flash-lite"
    nexus_vision_model: str = "gpt-4o"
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
