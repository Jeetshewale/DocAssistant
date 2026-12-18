from datetime import UTC, datetime

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import sessionmaker

from docassist.config import Settings
from docassist.guardrails.input import check_question
from docassist.guardrails.pii import QUESTION_ENTITIES, mask_pii
from docassist.storage.engine import build_engine
from docassist.storage.models import MemoryRow

MAX_MEMORY_CHARS = 300
MAX_MEMORIES = 20


class MemoryRepository:
    """Short notes a user asked the agent to remember. Only the user adds them."""

    def __init__(self, engine: Engine) -> None:
        if engine.dialect.name == "sqlite":
            MemoryRow.__table__.create(engine, checkfirst=True)
        self._sessions = sessionmaker(engine, expire_on_commit=False)

    def add(self, user_id: int, text: str) -> MemoryRow:
        # Memories go into future prompts, so they get the same checks as questions.
        cleaned = mask_pii(check_question(text), QUESTION_ENTITIES)
        if len(cleaned) > MAX_MEMORY_CHARS:
            raise ValueError(f"a memory can be at most {MAX_MEMORY_CHARS} characters")
        with self._sessions.begin() as session:
            count = session.scalar(
                select(func.count())
                .select_from(MemoryRow)
                .where(MemoryRow.user_id == user_id)
            )
            if count >= MAX_MEMORIES:
                raise ValueError(
                    f"you can keep at most {MAX_MEMORIES} memories; delete one first"
                )
            row = MemoryRow(user_id=user_id, text=cleaned, created_at=datetime.now(UTC))
            session.add(row)
        return row

    def for_user(self, user_id: int) -> list[MemoryRow]:
        stmt = (
            select(MemoryRow).where(MemoryRow.user_id == user_id).order_by(MemoryRow.id)
        )
        with self._sessions() as session:
            return list(session.scalars(stmt))

    def delete(self, user_id: int, memory_id: int) -> bool:
        """Delete one of the user's own memories. False if it isn't theirs."""
        with self._sessions.begin() as session:
            row = session.get(MemoryRow, memory_id)
            if row is None or row.user_id != user_id:
                return False
            session.delete(row)
            return True


def build_memory_repository(settings: Settings) -> MemoryRepository:
    return MemoryRepository(build_engine(settings))
