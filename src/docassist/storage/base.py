from dataclasses import dataclass
from typing import Protocol

from docassist.documents.chunking import Chunk


@dataclass
class SearchHit:
    filename: str
    page: int
    text: str
    score: float


class Store(Protocol):
    def add_document(self, filename: str) -> int: ...

    def add_chunks(
        self,
        document_id: int,
        chunks: list[Chunk],
        vectors: list[list[float]],
        model_name: str,
    ) -> None: ...

    def list_documents(self) -> list[tuple[int, str]]: ...

    def search(
        self, query_vector: list[float], top_k: int, model_name: str
    ) -> list[SearchHit]: ...

    def close(self) -> None: ...
