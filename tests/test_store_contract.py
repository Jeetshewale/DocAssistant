import threading

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

from docassist.config import get_settings
from docassist.documents.chunking import Chunk
from docassist.storage.base import Access
from docassist.storage.models import Base
from docassist.storage.postgres_store import PostgresStore
from docassist.storage.sqlite_store import SQLiteStore

ALL = Access.everything()


@pytest.fixture(params=["sqlite", "postgres"])
def store(request, tmp_path):
    if request.param == "sqlite":
        s = SQLiteStore(tmp_path / "contract.db")
        yield s
        s.close()
        return

    try:
        url = get_settings().database_url.set(database="docassist_test")
        engine = create_engine(url)
        with engine.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    except (ValidationError, OperationalError):
        pytest.skip("test Postgres database is not available")
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    s = PostgresStore(url)
    yield s
    s.close()
    Base.metadata.drop_all(engine)
    engine.dispose()


def _chunks():
    return [Chunk(page=1, index=0, text="alpha"), Chunk(page=2, index=1, text="beta")]


def test_add_and_list_documents(store):
    doc_id = store.add_document("a.pdf", owner_id=1)
    assert store.list_documents(ALL) == [(doc_id, "a.pdf")]


def test_search_ranks_closest_first(store):
    doc_id = store.add_document("a.pdf", owner_id=1)
    store.add_chunks(doc_id, _chunks(), [[1.0, 0.0], [0.0, 1.0]], "m")
    hits = store.search([0.9, 0.1], 2, "m", ALL)
    assert [h.page for h in hits] == [1, 2]
    assert hits[0].score > hits[1].score


def test_search_ignores_other_embedding_models(store):
    doc_id = store.add_document("a.pdf", owner_id=1)
    store.add_chunks(doc_id, _chunks(), [[1.0, 0.0], [0.0, 1.0]], "m")
    assert store.search([1.0, 0.0], 2, "other-model", ALL) == []


def test_top_k_limits_results(store):
    doc_id = store.add_document("a.pdf", owner_id=1)
    store.add_chunks(doc_id, _chunks(), [[1.0, 0.0], [0.0, 1.0]], "m")
    assert len(store.search([1.0, 0.0], 1, "m", ALL)) == 1


def test_store_can_be_used_from_another_thread(store):
    doc_id = store.add_document("a.pdf", owner_id=1)
    results = []
    worker = threading.Thread(target=lambda: results.append(store.list_documents(ALL)))
    worker.start()
    worker.join()
    assert results == [[(doc_id, "a.pdf")]]


@pytest.fixture
def three_docs(store):
    for name, owner, shared in [
        ("alice.pdf", 1, False),
        ("bob.pdf", 2, False),
        ("handbook.pdf", None, True),
    ]:
        doc_id = store.add_document(name, owner_id=owner, shared=shared)
        store.add_chunks(doc_id, [Chunk(page=1, index=0, text=name)], [[1.0, 0.0]], "m")
    return store


def _names(hits):
    return sorted(h.filename for h in hits)


def test_user_sees_own_and_shared_documents_only(three_docs):
    alice = Access(user_id=1)
    assert _names(three_docs.search([1.0, 0.0], 10, "m", alice)) == [
        "alice.pdf",
        "handbook.pdf",
    ]
    assert sorted(n for _, n in three_docs.list_documents(alice)) == [
        "alice.pdf",
        "handbook.pdf",
    ]


def test_see_all_sees_everything(three_docs):
    assert _names(three_docs.search([1.0, 0.0], 10, "m", ALL)) == [
        "alice.pdf",
        "bob.pdf",
        "handbook.pdf",
    ]


def test_no_user_sees_only_shared(three_docs):
    hits = three_docs.search([1.0, 0.0], 10, "m", Access.shared_only())
    assert _names(hits) == ["handbook.pdf"]
