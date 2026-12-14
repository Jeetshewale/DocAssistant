from docassist.config import Settings
from docassist.storage.base import Store


def build_store(settings: Settings) -> Store:
    backend = settings.store_backend
    if backend == "sqlite":
        from docassist.storage.sqlite_store import SQLiteStore

        return SQLiteStore(settings.sqlite_path)
    raise ValueError(f"unknown store backend: {backend!r}")
