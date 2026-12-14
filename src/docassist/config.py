from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    gemini_api_key: SecretStr
    gemini_model: str
    embedding_model: str
    llm_backend: str = "gemini"
    compat_base_url: str = "http://localhost:11434/v1"
    compat_model: str = ""
    compat_api_key: SecretStr = SecretStr("ollama")
    embedding_backend: str = "gemini"
    local_embedding_model: str = ""
    store_backend: str = "sqlite"
    sqlite_path: str = "docassist.db"


@lru_cache
def get_settings() -> Settings:
    return Settings()
