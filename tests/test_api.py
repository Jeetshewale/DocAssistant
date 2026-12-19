import re
import zlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from docassist.api import main
from docassist.api.auth import get_current_user
from docassist.auth.users import User
from docassist.storage.sqlite_store import SQLiteStore

FIXTURES = Path(__file__).parent / "fixtures"


class FakeEmbedder:
    model_name = "fake"

    def _vec(self, text: str) -> list[float]:
        v = [0.0] * 256
        for word in re.findall(r"[a-z]+", text.lower()):
            v[zlib.crc32(word.encode()) % 256] += 1.0
        return v

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vec(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vec(text)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "UPLOAD_DIR", tmp_path / "uploads")
    db_file = tmp_path / "test.db"

    def store_override():
        store = SQLiteStore(db_file)
        try:
            yield store
        finally:
            store.close()

    main.app.dependency_overrides[main.get_store] = store_override
    main.app.dependency_overrides[main.get_embedder] = FakeEmbedder
    main.app.dependency_overrides[get_current_user] = lambda: User(
        1, "admin", "admin", True
    )
    yield TestClient(main.app)
    main.app.dependency_overrides.clear()


def _upload(client, name, content, mime="application/pdf"):
    return client.post("/documents", files={"file": (name, content, mime)})


def test_upload_and_list(client):
    pdf = (FIXTURES / "sample.pdf").read_bytes()
    response = _upload(client, "sample.pdf", pdf)
    assert response.status_code == 201
    assert response.json()["filename"] == "sample.pdf"
    listing = client.get("/documents").json()
    assert [d["filename"] for d in listing] == ["sample.pdf"]


def test_wrong_extension_rejected(client):
    assert _upload(client, "notes.txt", b"hello", "text/plain").status_code == 400


def test_fake_pdf_content_rejected(client):
    assert _upload(client, "evil.pdf", b"not really a pdf").status_code == 400


def test_too_large_rejected(client):
    main.app.dependency_overrides[main.get_upload_limit] = lambda: 10
    assert _upload(client, "big.pdf", b"%PDF-" + b"x" * 100).status_code == 413


def test_path_trick_in_filename_is_harmless(client, tmp_path):
    pdf = (FIXTURES / "sample.pdf").read_bytes()
    response = _upload(client, "..\\..\\evil.pdf", pdf)
    assert response.status_code == 201
    assert response.json()["filename"] == "evil.pdf"  # the folder part was removed
    assert list((tmp_path / "uploads").iterdir()) == []  # nothing escaped, nothing left
