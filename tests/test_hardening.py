import io
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import UploadFile
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from docassist.agent.memory import MemoryRepository
from docassist.agent.skills import SkillLibrary
from docassist.agent.types import Message
from docassist.api import main
from docassist.api.auth import get_current_user
from docassist.api.uploads import UploadRejected, safe_filename, save_upload
from docassist.auth.users import User
from docassist.observability.store import TraceRepository
from docassist.storage.sqlite_store import SQLiteStore

VIEWER = User(2, "reader", "viewer", True)
ADMIN = User(1, "admin", "admin", True)
PDF = b"%PDF-1.4 fake pdf body"


def _upload(data: bytes, name: str) -> UploadFile:
    return UploadFile(file=io.BytesIO(data), filename=name)


def test_safe_filename_drops_folders():
    assert safe_filename("../../.env/passwd.pdf") == "passwd.pdf"
    assert safe_filename("my policy?.pdf") == "my policy_.pdf"
    assert safe_filename("..\\..\\evil.pdf") == "evil.pdf"


def test_upload_rejects_other_file_types(tmp_path):
    with pytest.raises(UploadRejected, match="only PDF"):
        save_upload(_upload(b"MZ...", "tool.exe"), 1_000_000, tmp_path)


def test_upload_rejects_a_fake_pdf(tmp_path):
    with pytest.raises(UploadRejected, match="doesn't match"):
        save_upload(_upload(b"MZ not really a pdf", "virus.pdf"), 1_000_000, tmp_path)
    assert list(tmp_path.iterdir()) == []  # nothing left behind


def test_upload_rejects_big_files(tmp_path):
    with pytest.raises(UploadRejected) as err:
        save_upload(_upload(PDF + b"x" * 2_000_000, "big.pdf"), 1_000_000, tmp_path)
    assert err.value.status == 413


def test_upload_accepts_a_real_pdf(tmp_path):
    path, name = save_upload(_upload(PDF, "policy.pdf"), 1_000_000, tmp_path)
    assert name == "policy.pdf" and path.read_bytes() == PDF


class FakeLLM:
    def generate(self, history, tools):
        return Message(role="assistant", text="hello")


class FakeEmbedder:
    model_name = "fake"

    def embed_documents(self, texts):
        return [[1.0, 0.0] for _ in texts]

    def embed_query(self, text):
        return [1.0, 0.0]


@pytest.fixture
def env(tmp_path):
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    traces, memories = TraceRepository(engine), MemoryRepository(engine)
    state = {"user": VIEWER}

    def store_override():
        store = SQLiteStore(":memory:")
        try:
            yield store
        finally:
            store.close()

    overrides = main.app.dependency_overrides
    overrides[main.get_store] = store_override
    overrides[main.get_embedder] = FakeEmbedder
    overrides[main.get_skills] = lambda: SkillLibrary(tmp_path)
    overrides[main.get_llm] = FakeLLM
    overrides[main.get_traces] = lambda: traces
    overrides[main.get_memories] = lambda: memories
    overrides[main.get_question_limit] = lambda: 2
    overrides[get_current_user] = lambda: state["user"]
    yield TestClient(main.app), state, traces
    overrides.clear()


def test_count_since_counts_only_recent_questions(env):
    client, _, traces = env
    client.post("/ask", json={"question": "hello"})
    assert traces.count_since(2, datetime.now(UTC) - timedelta(hours=1)) == 1
    assert traces.count_since(2, datetime.now(UTC) + timedelta(hours=1)) == 0


def test_daily_limit_blocks_the_next_question(env):
    client, _, _ = env
    for _ in range(2):
        assert client.post("/ask", json={"question": "hello"}).status_code == 200
    response = client.post("/ask", json={"question": "hello"})
    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0


def test_admins_have_no_daily_limit(env):
    client, state, _ = env
    state["user"] = ADMIN
    for _ in range(3):
        assert client.post("/ask", json={"question": "hello"}).status_code == 200


def test_usage_reports_questions_left(env):
    client, _, _ = env
    client.post("/ask", json={"question": "hello"})
    assert client.get("/usage").json() == {
        "used": 1,
        "limit": 2,
        "left": 1,
        "unlimited": False,
    }


def test_health():
    assert TestClient(main.app).get("/health").json() == {"status": "ok"}


def test_cors_allows_only_listed_websites():
    client = TestClient(main.app)
    headers = {"Access-Control-Request-Method": "POST"}
    ok = client.options("/ask", headers={**headers, "Origin": "http://localhost:3000"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:3000"
    bad = client.options("/ask", headers={**headers, "Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in bad.headers
