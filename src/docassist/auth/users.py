from dataclasses import dataclass

from sqlalchemy import Engine, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from docassist.auth.passwords import hash_password, verify_dummy, verify_password
from docassist.config import Settings
from docassist.storage.models import UserRow

ROLES = ("admin", "editor", "viewer")
MIN_PASSWORD_LENGTH = 12


@dataclass(frozen=True)
class User:
    id: int
    username: str
    role: str
    is_active: bool


def _to_user(row: UserRow) -> User:
    return User(row.id, row.username, row.role, row.is_active)


class UserRepository:
    def __init__(self, engine: Engine) -> None:
        if engine.dialect.name == "sqlite":
            # Postgres gets this table from an Alembic migration instead.
            UserRow.__table__.create(engine, checkfirst=True)
        self._sessions = sessionmaker(engine, expire_on_commit=False)

    def create(self, username: str, password: str, role: str) -> User:
        username = username.strip().lower()
        if role not in ROLES:
            raise ValueError(f"role must be one of {ROLES}")
        if len(password) < MIN_PASSWORD_LENGTH:
            raise ValueError(
                f"password must be at least {MIN_PASSWORD_LENGTH} characters"
            )
        row = UserRow(
            username=username, password_hash=hash_password(password), role=role
        )
        try:
            with self._sessions.begin() as session:
                session.add(row)
        except IntegrityError:
            raise ValueError(f"user {username!r} already exists") from None
        return _to_user(row)

    def get(self, user_id: int) -> User | None:
        with self._sessions() as session:
            row = session.get(UserRow, user_id)
            return _to_user(row) if row else None

    def authenticate(self, username: str, password: str) -> User | None:
        stmt = select(UserRow).where(UserRow.username == username.strip().lower())
        with self._sessions() as session:
            row = session.scalars(stmt).first()
        if row is None:
            verify_dummy(password)
            return None
        if not row.is_active or not verify_password(password, row.password_hash):
            return None
        return _to_user(row)


def build_user_repository(settings: Settings) -> UserRepository:
    if settings.store_backend == "postgres":
        return UserRepository(create_engine(settings.database_url))
    return UserRepository(
        create_engine(
            f"sqlite:///{settings.sqlite_path}",
            connect_args={"check_same_thread": False},
        )
    )
