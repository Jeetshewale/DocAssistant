import json
import logging
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from typing import Any

from docassist.agent.types import Message, Tool
from docassist.llm.base import LLM

log = logging.getLogger("docassist.tracing")

MAX_TEXT = 2000
MAX_DETAIL = 500


@dataclass
class Step:
    seq: int
    kind: str  # "llm" or "tool"
    name: str
    duration_ms: int
    ok: bool
    detail: str


@dataclass
class TraceRecord:
    id: str
    user_id: int | None
    role: str
    question: str
    answer: str
    outcome: str
    started_at: datetime
    duration_ms: int
    steps: list[Step] = field(default_factory=list)


class Tracer:
    """Records one question from start to finish, then hands it to a sink."""

    def __init__(
        self,
        user_id: int | None = None,
        role: str = "",
        sink: Callable[[TraceRecord], None] | None = None,
    ) -> None:
        self.id = uuid.uuid4().hex
        self.user_id = user_id
        self.role = role
        self.question = ""
        self.answer = ""
        self.outcome = "unknown"
        self.steps: list[Step] = []
        self._sink = sink
        self._started_at = datetime.now(UTC)
        self._t0 = time.perf_counter()

    def add_step(self, kind: str, name: str, t0: float, ok: bool, detail: str) -> None:
        self.steps.append(
            Step(
                seq=len(self.steps) + 1,
                kind=kind,
                name=name,
                duration_ms=_ms_since(t0),
                ok=ok,
                detail=detail[:MAX_DETAIL],
            )
        )

    def wrap_llm(self, llm: LLM) -> LLM:
        return TracedLLM(llm, self)

    def wrap_tools(self, tools: dict[str, Tool]) -> dict[str, Tool]:
        return {
            name: replace(tool, func=self._timed(tool)) for name, tool in tools.items()
        }

    def _timed(self, tool: Tool) -> Callable[..., Any]:
        def call(**kwargs: Any) -> Any:
            t0 = time.perf_counter()
            try:
                output = tool.func(**kwargs)
            except Exception as exc:
                self.add_step(
                    "tool", tool.name, t0, False, f"{type(exc).__name__}: {exc}"
                )
                raise
            # Arguments only: tool outputs can hold private document text.
            self.add_step("tool", tool.name, t0, True, json.dumps(kwargs, default=str))
            return output

        return call

    def finish(self) -> None:
        if self._sink is None:
            return
        record = TraceRecord(
            id=self.id,
            user_id=self.user_id,
            role=self.role,
            question=self.question[:MAX_TEXT],
            answer=self.answer[:MAX_TEXT],
            outcome=self.outcome,
            started_at=self._started_at,
            duration_ms=_ms_since(self._t0),
            steps=self.steps,
        )
        try:
            self._sink(record)
        except Exception:
            # Tracing must never break the answer: log the failure and move on.
            log.exception("could not save trace %s", self.id)


class TracedLLM:
    """Wraps any LLM backend and records each call as a step."""

    def __init__(self, inner: LLM, tracer: Tracer) -> None:
        self._inner = inner
        self._tracer = tracer

    def generate(self, history: list[Message], tools: list[Tool]) -> Message:
        t0 = time.perf_counter()
        try:
            reply = self._inner.generate(history, tools)
        except Exception as exc:
            self._tracer.add_step("llm", "generate", t0, False, type(exc).__name__)
            raise
        names = ", ".join(c.name for c in reply.tool_calls)
        detail = f"asked for: {names}" if names else "final answer"
        self._tracer.add_step("llm", "generate", t0, True, detail)
        return reply


def _ms_since(t0: float) -> int:
    return int((time.perf_counter() - t0) * 1000)
