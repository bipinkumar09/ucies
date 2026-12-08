"""API configuration using pydantic-settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    """API settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000

    # CORS
    cors_origins: List[str] = ["*"]

    # Database
    data_dir: str = "./data"

    # UJIS Integration (ISS-021)
    ujis_endpoint: str = ""
    ujis_api_key: str = ""
    ujis_timeout: int = 30

    # Security
    require_caller_identity: bool = True
    max_request_size: int = 10_485_760  # 10MB


def get_settings() -> Settings:
    """Get settings instance (cached)."""
    return Settings()