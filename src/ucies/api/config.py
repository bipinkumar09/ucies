"""API configuration using pydantic-settings."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """API settings loaded from environment variables.

    Environment variables use the ``UCIES_`` prefix (e.g. ``UCIES_DATA_DIR``,
    ``UCIES_DEBUG``) so they cannot clash with unrelated environment
    variables; the ``ucies`` CLI and docs use the same names.
    """

    model_config = SettingsConfigDict(
        env_prefix="UCIES_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000

    # CORS (comma-separated env list; default is local dev only)
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    # Database
    data_dir: str = "./data"

    # UJIS Integration (ISS-021)
    ujis_endpoint: str = ""
    ujis_api_key: str = ""
    ujis_timeout: int = 30

    # Security
    require_caller_identity: bool = True
    max_request_size: int = 10_485_760  # 10MB


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Get settings instance (cached)."""
    return Settings()
