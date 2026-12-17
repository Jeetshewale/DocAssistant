import uuid
from collections.abc import Iterator
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, UploadFile
from pydantic import BaseModel, Field

from docassist.agent.loop import MaxStepsExceededError
from docassist.agent.service import ask, build_system_prompt
from docassist.agent.skills import SkillLibrary
from docassist.api.auth import CurrentUser, require_role
from docassist.api.auth import router as auth_router
from docassist.auth.permissions import document_access
from docassist.auth.users import User
from docassist.config import get_settings
from docassist.documents.ingest import ingest_file
from docassist.embeddings.base import Embedder
from docassist.embeddings.factory import build_embedder
from docassist.guardrails.input import GuardrailViolation
from docassist.llm.base import LLM
from docassist.llm.factory import build_llm
from docassist.observability.logs import configure_logging
from docassist.observability.store import TraceRepository, build_trace_repository
from docassist.observability.tracing import Tracer
from docassist.storage.base import Store
from docassist.storage.factory import build_store
from docassist.tools.registry import ToolContext

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
UPLOAD_DIR = Path("uploads")
# allowed extension -> the first bytes a real file of that type starts with
ALLOWED = {".pdf": b"%PDF-", ".docx": b"PK"}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    configure_logging(get_settings().log_level)
    yield


app = FastAPI(title="Document Assistant", lifespan=lifespan)
app.include_router(auth_router)


def get_store() -> Iterator[Store]:
    store = build_store(get_settings())
    try:
        yield store
    finally:
        store.close()


def get_embedder() -> Embedder:
    return build_embedder(get_settings())


@lru_cache
def get_skills() -> SkillLibrary:
    return SkillLibrary(get_settings().skills_dir)


@lru_cache
def get_traces() -> TraceRepository:
    return build_trace_repository(get_settings())


StoreDep = Annotated[Store, Depends(get_store)]
EmbedderDep = Annotated[Embedder, Depends(get_embedder)]
SkillsDep = Annotated[SkillLibrary, Depends(get_skills)]
EditorDep = Annotated[User, Depends(require_role("admin", "editor"))]
TracesDep = Annotated[TraceRepository, Depends(get_traces)]


def get_llm(skills: SkillsDep) -> LLM:
    return build_llm(get_settings(), build_system_prompt(skills))


LLMDep = Annotated[LLM, Depends(get_llm)]


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class ToolCallOut(BaseModel):
    name: str
    args: dict[str, Any]


class AskResponse(BaseModel):
    answer: str
    tool_calls: list[ToolCallOut]
    trace_id: str


@app.post("/documents", status_code=201)
def upload_document(
    user: EditorDep,
    file: UploadFile,
    store: StoreDep,
    embedder: EmbedderDep,
    shared: bool = False,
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
        document_id = ingest_file(
            saved, original_name, embedder, store, owner_id=user.id, shared=shared
        )
    except ValueError as exc:
        saved.unlink(missing_ok=True)
        raise HTTPException(422, str(exc)) from exc
    return {"id": document_id, "filename": original_name}


@app.get("/documents")
def list_documents(user: CurrentUser, store: StoreDep):
    access = document_access(user.id, user.role)
    return [{"id": i, "filename": name} for i, name in store.list_documents(access)]


@app.post("/ask", response_model=AskResponse)
def ask_question(
    user: CurrentUser,
    body: AskRequest,
    store: StoreDep,
    embedder: EmbedderDep,
    skills: SkillsDep,
    llm: LLMDep,
    traces: TracesDep,
):
    calls: list[dict[str, Any]] = []
    ctx = ToolContext(
        store=store,
        embedder=embedder,
        skills=skills,
        access=document_access(user.id, user.role),
    )
    tracer = Tracer(user_id=user.id, role=user.role, sink=traces.save)
    try:
        answer = ask(
            body.question,
            user.role,
            llm,
            ctx,
            on_tool_call=lambda call, _output: calls.append(
                {"name": call.name, "args": call.args}
            ),
            tracer=tracer,
        )
    except MaxStepsExceededError:
        raise HTTPException(
            502, "the agent did not finish; try a simpler question"
        ) from None
    except GuardrailViolation as exc:
        raise HTTPException(400, f"{exc.code}: {exc}") from None
    return {"answer": answer, "tool_calls": calls, "trace_id": tracer.id}
