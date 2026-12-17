from sqlalchemy import Engine, select
from sqlalchemy.orm import sessionmaker

from docassist.config import Settings
from docassist.observability.tracing import TraceRecord
from docassist.storage.engine import build_engine
from docassist.storage.models import TraceRow, TraceStepRow


class TraceRepository:
    def __init__(self, engine: Engine) -> None:
        if engine.dialect.name == "sqlite":
            # Postgres gets these tables from an Alembic migration instead.
            TraceRow.__table__.create(engine, checkfirst=True)
            TraceStepRow.__table__.create(engine, checkfirst=True)
        self._sessions = sessionmaker(engine, expire_on_commit=False)

    def save(self, record: TraceRecord) -> None:
        with self._sessions.begin() as session:
            session.add(
                TraceRow(
                    id=record.id,
                    user_id=record.user_id,
                    role=record.role,
                    question=record.question,
                    answer=record.answer,
                    outcome=record.outcome,
                    started_at=record.started_at,
                    duration_ms=record.duration_ms,
                    llm_calls=sum(s.kind == "llm" for s in record.steps),
                    tool_calls=sum(s.kind == "tool" for s in record.steps),
                )
            )
            session.flush()  # the trace row must exist before its steps
            session.add_all(
                [
                    TraceStepRow(
                        trace_id=record.id,
                        seq=s.seq,
                        kind=s.kind,
                        name=s.name,
                        duration_ms=s.duration_ms,
                        ok=s.ok,
                        detail=s.detail,
                    )
                    for s in record.steps
                ]
            )

    def recent(self, limit: int = 10) -> list[TraceRow]:
        stmt = select(TraceRow).order_by(TraceRow.started_at.desc()).limit(limit)
        with self._sessions() as session:
            return list(session.scalars(stmt))

    def steps(self, trace_id: str) -> list[TraceStepRow]:
        stmt = (
            select(TraceStepRow)
            .where(TraceStepRow.trace_id == trace_id)
            .order_by(TraceStepRow.seq)
        )
        with self._sessions() as session:
            return list(session.scalars(stmt))


def build_trace_repository(settings: Settings) -> TraceRepository:
    return TraceRepository(build_engine(settings))
