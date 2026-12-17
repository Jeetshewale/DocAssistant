from pathlib import Path

from docassist.documents.chunking import chunk_pages
from docassist.documents.parsers import parse_docx, parse_pdf
from docassist.embeddings.base import Embedder
from docassist.storage.base import Store


def ingest_file(
    path: str | Path,
    display_name: str,
    embedder: Embedder,
    store: Store,
    owner_id: int | None = None,
    shared: bool = False,
) -> int:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        pages = parse_pdf(path)
    elif suffix == ".docx":
        pages = parse_docx(path)
    else:
        raise ValueError(f"unsupported file type: {suffix}")

    chunks = chunk_pages(pages)
    vectors = embedder.embed_documents([c.text for c in chunks])
    document_id = store.add_document(display_name, owner_id=owner_id, shared=shared)
    store.add_chunks(document_id, chunks, vectors, embedder.model_name)
    return document_id
