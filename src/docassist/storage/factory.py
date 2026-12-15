from docassist.config import Settings
from docassist.storage.base import Store


def build_store(settings: Settings) -> Store:
    backend = settings.store_backend
    if backend == "sqlite":
        from docassist.storage.sqlite_store import SQLiteStore

        return SQLiteStore(settings.sqlite_path)
    if backend == "postgres":
        from docassist.storage.postgres_store import PostgresStore

        if not settings.postgres_db:
            raise ValueError("POSTGRES_DB is required for the postgres store backend")
        return PostgresStore(settings.database_url)
    raise ValueError(f"unknown store backend: {backend!r}")
