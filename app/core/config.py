from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Overthink API"
    app_version: str = "0.1.0"
    environment: str = "development"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.2"
    ai_timeout_seconds: float = 30.0

    model_config = SettingsConfigDict(env_prefix="OVERTHINK_")


@lru_cache
def get_settings() -> Settings:
    return Settings()
