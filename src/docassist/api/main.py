from collections.abc import Iterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from docassist.agent.factory import build_agent_llm
from docassist.agent.loop import MaxStepsExceededError
from docassist.agent.memory import MemoryRepository, build_memory_repository
from docassist.agent.service import ask
from docassist.agent.skills import SkillLibrary
from docassist.api.auth import CurrentUser, require_role
from docassist.api.auth import router as auth_router
from docassist.api.uploads import UploadRejected, save_upload
from docassist.auth.permissions import document_access
from docassist.auth.users import User
from docassist.config import get_settings
from docassist.documents.ingest import ingest_file
from docassist.embeddings.base import Embedder
from docassist.embeddings.factory import build_embedder
from docassist.guardrails.input import GuardrailViolation
from docassist.guardrails.pii import QUESTION_ENTITIES, mask_pii
from docassist.llm.base import LLM
from docassist.observability.logs import configure_logging
from docassist.observability.store import TraceRepository, build_trace_repository
from docassist.observability.tracing import Tracer
from docassist.storage.base import Store
from docassist.storage.factory import build_store
from docassist.tools.registry import ToolContext

UPLOAD_DIR = Path("uploads")
# allowed extension -> the first bytes a real file of that type starts with


@asynccontextmanager
async def lifespan(_app: FastAPI):
    configure_logging(get_settings().log_level)
    yield


app = FastAPI(title="Document Assistant", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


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


def get_question_limit() -> int:
    return get_settings().daily_question_limit


LimitDep = Annotated[int, Depends(get_question_limit)]


def get_upload_limit() -> int:
    return get_settings().max_upload_mb * 1_000_000


UploadLimitDep = Annotated[int, Depends(get_upload_limit)]


def start_of_today() -> datetime:
    return datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)


def check_quota(user: User, traces: TraceRepository, limit: int) -> None:
    if user.role == "admin":
        return
    if traces.count_since(user.id, start_of_today()) >= limit:
        wait = start_of_today() + timedelta(days=1) - datetime.now(UTC)
        raise HTTPException(
            429,
            f"Daily limit of {limit} questions reached. It resets at midnight UTC.",
            headers={"Retry-After": str(int(wait.total_seconds()))},
        )


def is_rate_limited(exc: Exception) -> bool:
    text = str(exc)
    return "429" in text or "RESOURCE_EXHAUSTED" in text


def get_llm(skills: SkillsDep) -> LLM:
    return build_agent_llm(get_settings(), skills)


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
    max_bytes: UploadLimitDep,
    shared: bool = False,
):
    if shared and user.role != "admin":
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "only admins can share documents with everyone"
        )
    try:
        saved, original_name = save_upload(file, max_bytes, UPLOAD_DIR)
    except UploadRejected as exc:
        raise HTTPException(exc.status, str(exc)) from None
    try:
        document_id = ingest_file(
            saved, original_name, embedder, store, owner_id=user.id, shared=shared
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    finally:
        saved.unlink(missing_ok=True)  # the text is in the database now; drop the file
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
    limit: LimitDep,
):
    check_quota(user, traces, limit)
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
    except Exception as exc:
        if is_rate_limited(exc):
            raise HTTPException(
                503,
                "The AI service is busy. Please try again in a minute.",
                headers={"Retry-After": "60"},
            ) from None
        raise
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


@app.get("/usage")
def usage(user: CurrentUser, traces: TracesDep, limit: LimitDep):
    used = traces.count_since(user.id, start_of_today())
    return {
        "used": used,
        "limit": limit,
        "left": max(0, limit - used),
        "unlimited": user.role == "admin",
    }
