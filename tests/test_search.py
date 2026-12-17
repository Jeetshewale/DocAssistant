import re
import zlib
from pathlib import Path

from docassist.documents.ingest import ingest_file
from docassist.storage.sqlite_store import SQLiteStore
from docassist.tools.registry import ToolContext, build_tools
from docassist.storage.base import Access

FIXTURES = Path(__file__).parent / "fixtures"
DIMS = 256


class FakeEmbedder:
    model_name = "fake"

    def _vec(self, text: str) -> list[float]:
        v = [0.0] * DIMS
        for word in re.findall(r"[a-z]+", text.lower()):
            v[zlib.crc32(word.encode()) % DIMS] += 1.0
        return v

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vec(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vec(text)


def _store_with_sample() -> tuple[SQLiteStore, FakeEmbedder]:
    store = SQLiteStore(":memory:")
    embedder = FakeEmbedder()
    ingest_file(FIXTURES / "sample.pdf", "sample.pdf", embedder, store)
    return store, embedder


def test_sick_leave_question_finds_page_2():
    store, embedder = _store_with_sample()
    hits = store.search(
        embedder.embed_query("sick leave doctor note"), 1, "fake", Access.everything()
    )
    assert hits[0].page == 2
    assert hits[0].filename == "sample.pdf"


def test_vacation_question_finds_page_1():
    store, embedder = _store_with_sample()
    hits = store.search(
        embedder.embed_query("vacation days carried over"),
        1,
        "fake",
        Access.everything(),
    )
    assert hits[0].page == 1


def test_other_embedding_model_is_not_searched():
    store, embedder = _store_with_sample()
    assert (
        store.search(
            embedder.embed_query("vacation"), 3, "some-other-model", Access.everything()
        )
        == []
    )


def test_unsupported_file_type_is_rejected():
    store = SQLiteStore(":memory:")
    try:
        ingest_file("notes.txt", "notes.txt", FakeEmbedder(), store)
    except ValueError as exc:
        assert "unsupported" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_search_tool_returns_cited_passages():
    store, embedder = _store_with_sample()
    tools = build_tools(
        ToolContext(store=store, embedder=embedder, top_k=1, access=Access.everything())
    )
    out = tools["search_documents"].func(query="sick leave doctor note")
    assert "[sample.pdf p.2]" in out


def test_search_tool_on_empty_store():
    ctx = ToolContext(store=SQLiteStore(":memory:"), embedder=FakeEmbedder())
    out = build_tools(ctx)["search_documents"].func(query="anything")
    assert "No relevant" in out
