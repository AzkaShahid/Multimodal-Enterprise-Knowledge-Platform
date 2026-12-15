
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Nexus AI"
    app_env: str = "development"

    database_url: str

    jwt_secret_key: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    upload_directory: str = "data/uploads"
    max_upload_mb: int = 20

    cors_origins: list[str] = [
        "http://localhost:5173"
    ]

    nexus_llm_model: str = "qwen3:4b"
    ollama_url: str = "http://localhost:11434"

    nexus_vision_enabled: bool = False
    nexus_vision_model: str = "qwen2.5vl:3b"

    rag_default_mode: str = "hybrid"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


@lru_cache
def get_settings():
    return Settings()


settings = get_settings()
