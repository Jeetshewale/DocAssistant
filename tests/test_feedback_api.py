import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from docassist.agent.memory import MemoryRepository
from docassist.agent.skills import SkillLibrary
from docassist.agent.types import Message
from docassist.api import main
from docassist.api.auth import get_current_user
from docassist.auth.users import User
from docassist.observability.store import TraceRepository
from docassist.storage.sqlite_store import SQLiteStore

VIEWER = User(2, "reader", "viewer", True)
ADMIN = User(1, "admin", "admin", True)


class FakeLLM:
    def generate(self, history, tools):
        return Message(role="assistant", text="hello there")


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

    main.app.dependency_overrides[main.get_store] = store_override
    main.app.dependency_overrides[main.get_embedder] = FakeEmbedder
    main.app.dependency_overrides[main.get_skills] = lambda: SkillLibrary(tmp_path)
    main.app.dependency_overrides[main.get_llm] = FakeLLM
    main.app.dependency_overrides[main.get_traces] = lambda: traces
    main.app.dependency_overrides[main.get_memories] = lambda: memories
    main.app.dependency_overrides[get_current_user] = lambda: state["user"]
    yield TestClient(main.app), state, traces
    main.app.dependency_overrides.clear()


def _ask(client) -> str:
    return client.post("/ask", json={"question": "hello"}).json()["trace_id"]


def test_user_can_rate_their_own_answer(env):
    client, _, traces = env
    trace_id = _ask(client)
    response = client.post(
        "/feedback",
        json={
            "trace_id": trace_id,
            "rating": -1,
            "comment": "wrong, mail jane@example.com",
        },
    )
    assert response.status_code == 201
    saved = traces.feedback_for(trace_id)[0]
    assert saved.rating == -1
    assert "jane@example.com" not in saved.comment


def test_rating_an_unknown_trace_gives_404(env):
    client, _, _ = env
    response = client.post("/feedback", json={"trace_id": "0" * 32, "rating": 1})
    assert response.status_code == 404


def test_viewer_cannot_browse_traces(env):
    client, _, _ = env
    assert client.get("/admin/traces").status_code == 403


def test_admin_sees_traces_with_their_feedback(env):
    client, state, _ = env
    trace_id = _ask(client)
    client.post("/feedback", json={"trace_id": trace_id, "rating": -1})
    state["user"] = ADMIN
    listing = client.get("/admin/traces").json()
    assert listing[0]["id"] == trace_id and listing[0]["rating"] == -1
    detail = client.get(f"/admin/traces/{trace_id}").json()
    assert detail["feedback"] == [{"rating": -1, "comment": ""}]
    assert [s["kind"] for s in detail["steps"]] == ["llm"]


def test_memories_add_list_delete(env):
    client, _, _ = env
    created = client.post("/memories", json={"text": "Keep answers short"})
    assert created.status_code == 201
    memory_id = created.json()["id"]
    assert [m["text"] for m in client.get("/memories").json()] == ["Keep answers short"]
    assert client.delete(f"/memories/{memory_id}").status_code == 204
    assert client.get("/memories").json() == []
