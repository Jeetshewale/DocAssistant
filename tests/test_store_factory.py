import pytest

from docassist.config import Settings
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
    assert store.list_documents() == []
    store.close()
