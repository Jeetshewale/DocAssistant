from sqlalchemy import Engine, create_engine

from docassist.config import Settings


def build_engine(settings: Settings) -> Engine:
    """A SQLAlchemy engine for whichever database STORE_BACKEND chooses."""
    if settings.store_backend == "postgres":
        return create_engine(settings.database_url)
    return create_engine(
        f"sqlite:///{settings.sqlite_path}",
        connect_args={"check_same_thread": False},
    )
