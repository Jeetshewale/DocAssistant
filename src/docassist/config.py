from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", hide_input_in_errors=True
    )

    # LLM
    gemini_api_key: SecretStr
    gemini_model: str
    llm_backend: str = "gemini"
    compat_base_url: str = "http://localhost:11434/v1"
    compat_model: str = ""
    compat_api_key: SecretStr = SecretStr("ollama")

    # Embeddings
    embedding_model: str
    embedding_backend: str = "gemini"
    local_embedding_model: str = ""

    # Storage
    store_backend: str = "sqlite"
    sqlite_path: str = "docassist.db"
    postgres_user: str = ""
    postgres_password: SecretStr = SecretStr("")
    postgres_db: str = ""
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5432
    postgres_sslmode: str = ""  # "require" for cloud databases like Neon

    # External MCP server (optional)
    mcp_server_command: str = ""
    mcp_server_args: list[str] = []
    mcp_allowed_tools: list[str] = []

    # Skills
    skills_dir: str = "skills"

    # Auth
    jwt_secret: SecretStr = SecretStr("")
    jwt_expire_minutes: int = 30

    # Role used by the command-line tool (it runs on your own machine)
    cli_role: str = "admin"

    # Logging
    log_level: str = "INFO"
    daily_question_limit: int = 20
    allow_registration: bool = True
    max_upload_mb: int = 5
    cors_origins: list[str] = ["http://localhost:3000"]

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
            query={"sslmode": self.postgres_sslmode} if self.postgres_sslmode else {},
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
