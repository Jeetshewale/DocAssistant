import pytest

from docassist.config import Settings
from docassist.storage.base import Access
from docassist.storage.factory import build_store


def _settings(backend: str, **extra) -> Settings:
    return Settings(
        _env_file=None,
        gemini_api_key="fake-key-for-tests",
        gemini_model="some-model",
        embedding_model="some-embedding-model",
        store_backend=backend,
        **extra,
    )


def test_unknown_store_backend_is_rejected():
    with pytest.raises(ValueError, match="unknown store backend"):
        build_store(_settings("nope"))


def test_sqlite_backend_builds(tmp_path):
    store = build_store(_settings("sqlite", sqlite_path=str(tmp_path / "t.db")))
    assert store.list_documents(Access.everything()) == []
    store.close()


def test_postgres_backend_requires_a_database_name(monkeypatch):
    monkeypatch.delenv("POSTGRES_DB", raising=False)
    with pytest.raises(ValueError, match="POSTGRES_DB"):
        build_store(_settings("postgres"))
