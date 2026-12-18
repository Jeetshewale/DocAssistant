import uuid
from collections.abc import Iterator
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from docassist.agent.loop import MaxStepsExceededError
from docassist.agent.memory import MemoryRepository, build_memory_repository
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
from docassist.guardrails.pii import QUESTION_ENTITIES, mask_pii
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


@lru_cache
def get_memories() -> MemoryRepository:
    return build_memory_repository(get_settings())


StoreDep = Annotated[Store, Depends(get_store)]
EmbedderDep = Annotated[Embedder, Depends(get_embedder)]
SkillsDep = Annotated[SkillLibrary, Depends(get_skills)]
EditorDep = Annotated[User, Depends(require_role("admin", "editor"))]
TracesDep = Annotated[TraceRepository, Depends(get_traces)]
MemoriesDep = Annotated[MemoryRepository, Depends(get_memories)]
AdminDep = Annotated[User, Depends(require_role("admin"))]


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


class FeedbackRequest(BaseModel):
    trace_id: str = Field(min_length=32, max_length=32)
    rating: Literal[1, -1]
    comment: str = Field(default="", max_length=1000)


class MemoryRequest(BaseModel):
    text: str = Field(min_length=1, max_length=300)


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
    memories: MemoriesDep,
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
            memories=[m.text for m in memories.for_user(user.id)],
        )
    except MaxStepsExceededError:
        raise HTTPException(
            502, "the agent did not finish; try a simpler question"
        ) from None
    except GuardrailViolation as exc:
        raise HTTPException(400, f"{exc.code}: {exc}") from None
    return {"answer": answer, "tool_calls": calls, "trace_id": tracer.id}


@app.post("/feedback", status_code=201)
def give_feedback(user: CurrentUser, body: FeedbackRequest, traces: TracesDep):
    comment = mask_pii(body.comment, QUESTION_ENTITIES) if body.comment else ""
    if not traces.add_feedback(body.trace_id, user.id, body.rating, comment):
        raise HTTPException(404, "trace not found")
    return {"status": "saved"}


@app.get("/memories")
def list_memories(user: CurrentUser, memories: MemoriesDep):
    return [
        {"id": m.id, "text": m.text, "created_at": m.created_at}
        for m in memories.for_user(user.id)
    ]


@app.post("/memories", status_code=201)
def add_memory(user: CurrentUser, body: MemoryRequest, memories: MemoriesDep):
    try:
        memory = memories.add(user.id, body.text)
    except GuardrailViolation as exc:
        raise HTTPException(400, f"{exc.code}: {exc}") from None
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from None
    return {"id": memory.id, "text": memory.text}


@app.delete("/memories/{memory_id}", status_code=204)
def delete_memory(user: CurrentUser, memory_id: int, memories: MemoriesDep):
    if not memories.delete(user.id, memory_id):
        raise HTTPException(404, "memory not found")


@app.get("/admin/traces")
def list_traces(
    user: AdminDep, traces: TracesDep, limit: int = Query(20, ge=1, le=100)
):
    rows = traces.recent(limit)
    ratings = traces.ratings([t.id for t in rows])
    return [
        {
            "id": t.id,
            "started_at": t.started_at,
            "outcome": t.outcome,
            "duration_ms": t.duration_ms,
            "llm_calls": t.llm_calls,
            "tool_calls": t.tool_calls,
            "question": t.question,
            "rating": ratings.get(t.id, 0),
        }
        for t in rows
    ]


@app.get("/admin/traces/{trace_id}")
def get_trace(user: AdminDep, trace_id: str, traces: TracesDep):
    trace = traces.get(trace_id)
    if trace is None:
        raise HTTPException(404, "trace not found")
    return {
        "id": trace.id,
        "outcome": trace.outcome,
        "question": trace.question,
        "answer": trace.answer,
        "duration_ms": trace.duration_ms,
        "steps": [
            {
                "seq": s.seq,
                "kind": s.kind,
                "name": s.name,
                "ms": s.duration_ms,
                "ok": s.ok,
            }
            for s in traces.steps(trace_id)
        ],
        "feedback": [
            {"rating": f.rating, "comment": f.comment}
            for f in traces.feedback_for(trace_id)
        ],
    }
