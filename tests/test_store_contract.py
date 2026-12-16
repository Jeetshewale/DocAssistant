import threading

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

from docassist.config import get_settings
from docassist.documents.chunking import Chunk
from docassist.storage.models import Base
from docassist.storage.postgres_store import PostgresStore
from docassist.storage.sqlite_store import SQLiteStore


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
    doc_id = store.add_document("a.pdf")
    assert store.list_documents() == [(doc_id, "a.pdf")]


def test_search_ranks_closest_first(store):
    doc_id = store.add_document("a.pdf")
    store.add_chunks(doc_id, _chunks(), [[1.0, 0.0], [0.0, 1.0]], "m")
    hits = store.search([0.9, 0.1], 2, "m")
    assert [h.page for h in hits] == [1, 2]
    assert hits[0].score > hits[1].score


def test_search_ignores_other_embedding_models(store):
    doc_id = store.add_document("a.pdf")
    store.add_chunks(doc_id, _chunks(), [[1.0, 0.0], [0.0, 1.0]], "m")
    assert store.search([1.0, 0.0], 2, "other-model") == []


def test_top_k_limits_results(store):
    doc_id = store.add_document("a.pdf")
    store.add_chunks(doc_id, _chunks(), [[1.0, 0.0], [0.0, 1.0]], "m")
    assert len(store.search([1.0, 0.0], 1, "m")) == 1


def test_store_can_be_used_from_another_thread(store):
    doc_id = store.add_document("a.pdf")
    results = []
    worker = threading.Thread(target=lambda: results.append(store.list_documents()))
    worker.start()
    worker.join()
    assert results == [[(doc_id, "a.pdf")]]
