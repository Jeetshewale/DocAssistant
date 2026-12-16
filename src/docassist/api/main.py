import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, UploadFile

from docassist.api.auth import CurrentUser, require_role
from docassist.api.auth import router as auth_router
from docassist.auth.users import User
from docassist.config import get_settings
from docassist.documents.ingest import ingest_file
from docassist.embeddings.base import Embedder
from docassist.embeddings.factory import build_embedder
from docassist.storage.base import Store
from docassist.storage.factory import build_store

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
UPLOAD_DIR = Path("uploads")
# allowed extension -> the first bytes a real file of that type starts with
ALLOWED = {".pdf": b"%PDF-", ".docx": b"PK"}

app = FastAPI(title="Document Assistant")
app.include_router(auth_router)


def get_store() -> Iterator[Store]:
    store = build_store(get_settings())
    try:
        yield store
    finally:
        store.close()


def get_embedder() -> Embedder:
    return build_embedder(get_settings())


StoreDep = Annotated[Store, Depends(get_store)]
EmbedderDep = Annotated[Embedder, Depends(get_embedder)]
EditorDep = Annotated[User, Depends(require_role("admin", "editor"))]


@app.post("/documents", status_code=201)
def upload_document(
    user: EditorDep, file: UploadFile, store: StoreDep, embedder: EmbedderDep
):
    original_name = Path(file.filename or "").name  # for display only
    suffix = Path(original_name).suffix.lower()
    if suffix not in ALLOWED:
        raise HTTPException(400, "only .pdf and .docx files are allowed")

    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "file too large")
    if not data.startswith(ALLOWED[suffix]):
        raise HTTPException(400, "file content does not match its extension")

    UPLOAD_DIR.mkdir(exist_ok=True)
    saved = UPLOAD_DIR / f"{uuid.uuid4().hex}{suffix}"
    saved.write_bytes(data)
    try:
        document_id = ingest_file(saved, original_name, embedder, store)
    except ValueError as exc:
        saved.unlink(missing_ok=True)
        raise HTTPException(422, str(exc)) from exc
    return {"id": document_id, "filename": original_name}


@app.get("/documents")
def list_documents(user: CurrentUser, store: StoreDep):
    return [{"id": i, "filename": name} for i, name in store.list_documents()]
