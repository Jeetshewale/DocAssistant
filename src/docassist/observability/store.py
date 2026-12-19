from datetime import UTC, datetime

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import sessionmaker

from docassist.config import Settings
from docassist.observability.tracing import TraceRecord
from docassist.storage.engine import build_engine
from docassist.storage.models import FeedbackRow, TraceRow, TraceStepRow


class TraceRepository:
    def __init__(self, engine: Engine) -> None:
        if engine.dialect.name == "sqlite":
            # Postgres gets these tables from Alembic migrations instead.
            for table in (
                TraceRow.__table__,
                TraceStepRow.__table__,
                FeedbackRow.__table__,
            ):
                table.create(engine, checkfirst=True)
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

    def get(self, trace_id: str) -> TraceRow | None:
        with self._sessions() as session:
            return session.get(TraceRow, trace_id)

    def steps(self, trace_id: str) -> list[TraceStepRow]:
        stmt = (
            select(TraceStepRow)
            .where(TraceStepRow.trace_id == trace_id)
            .order_by(TraceStepRow.seq)
        )
        with self._sessions() as session:
            return list(session.scalars(stmt))

    def count_since(self, user_id: int, since: datetime) -> int:
        """How many questions this user asked since a moment in time."""
        stmt = (
            select(func.count())
            .select_from(TraceRow)
            .where(TraceRow.user_id == user_id, TraceRow.started_at >= since)
        )
        with self._sessions() as session:
            return session.scalar(stmt) or 0

    def add_feedback(
        self, trace_id: str, user_id: int, rating: int, comment: str
    ) -> bool:
        """Save or replace a user's vote. False if the trace isn't theirs."""
        with self._sessions.begin() as session:
            trace = session.get(TraceRow, trace_id)
            if trace is None or trace.user_id != user_id:
                return False
            existing = session.scalars(
                select(FeedbackRow).where(
                    FeedbackRow.trace_id == trace_id, FeedbackRow.user_id == user_id
                )
            ).first()
            now = datetime.now(UTC)
            if existing is None:
                session.add(
                    FeedbackRow(
                        trace_id=trace_id,
                        user_id=user_id,
                        rating=rating,
                        comment=comment,
                        created_at=now,
                    )
                )
            else:
                existing.rating = rating
                existing.comment = comment
                existing.created_at = now
            return True

    def feedback_for(self, trace_id: str) -> list[FeedbackRow]:
        stmt = select(FeedbackRow).where(FeedbackRow.trace_id == trace_id)
        with self._sessions() as session:
            return list(session.scalars(stmt))

    def ratings(self, trace_ids: list[str]) -> dict[str, int]:
        """The summed rating of each trace, for listing many at once."""
        if not trace_ids:
            return {}
        stmt = (
            select(FeedbackRow.trace_id, func.sum(FeedbackRow.rating))
            .where(FeedbackRow.trace_id.in_(trace_ids))
            .group_by(FeedbackRow.trace_id)
        )
        with self._sessions() as session:
            return {trace_id: int(total) for trace_id, total in session.execute(stmt)}


def build_trace_repository(settings: Settings) -> TraceRepository:
    return TraceRepository(build_engine(settings))
