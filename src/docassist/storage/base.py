from dataclasses import dataclass
from typing import Protocol, Self

from docassist.documents.chunking import Chunk


@dataclass
class SearchHit:
    filename: str
    page: int
    text: str
    score: float


@dataclass(frozen=True)
class Access:
    """Which documents a caller may read. The default sees only shared documents."""

    user_id: int | None = None
    see_all: bool = False

    @classmethod
    def everything(cls) -> Self:
        return cls(see_all=True)

    @classmethod
    def shared_only(cls) -> Self:
        return cls()


class Store(Protocol):
    def add_document(
        self, filename: str, owner_id: int | None = None, shared: bool = False
    ) -> int: ...

    def add_chunks(
        self,
        document_id: int,
        chunks: list[Chunk],
        vectors: list[list[float]],
        model_name: str,
    ) -> None: ...

    def list_documents(self, access: Access) -> list[tuple[int, str]]: ...

    def search(
        self, query_vector: list[float], top_k: int, model_name: str, access: Access
    ) -> list[SearchHit]: ...

    def close(self) -> None: ...
