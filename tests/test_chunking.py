import pytest

from docassist.documents.chunking import chunk_pages
from docassist.documents.parsers import Page


def test_short_page_is_one_chunk():
    chunks = chunk_pages([Page(1, "hello world")], size=100, overlap=10)
    assert len(chunks) == 1
    assert chunks[0].page == 1
    assert chunks[0].text == "hello world"


def test_overlap_sizes_indexes_and_page_numbers():
    chunks = chunk_pages([Page(3, "a" * 250)], size=100, overlap=20)
    assert [len(c.text) for c in chunks] == [100, 100, 90]
    assert [c.index for c in chunks] == [0, 1, 2]
    assert all(c.page == 3 for c in chunks)


def test_empty_input_gives_no_chunks():
    assert chunk_pages([]) == []


def test_overlap_must_be_smaller_than_size():
    with pytest.raises(ValueError):
        chunk_pages([Page(1, "text")], size=10, overlap=10)
