from sqlalchemy.engine import URL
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
    postgres_user: str = ""
    postgres_password: SecretStr = SecretStr("")
    postgres_db: str = ""
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5432

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
