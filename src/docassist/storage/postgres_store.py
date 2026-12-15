from sqlalchemy import create_engine, select
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

from docassist.documents.chunking import Chunk
from docassist.storage.base import SearchHit
from docassist.storage.models import ChunkRow, DocumentRow


class PostgresStore:
    def __init__(self, url: str | URL) -> None:
        self._engine = create_engine(url)
        self._sessions = sessionmaker(self._engine, expire_on_commit=False)

    def add_document(self, filename: str) -> int:
        with self._sessions.begin() as session:
            row = DocumentRow(filename=filename)
            session.add(row)
            session.flush()  # assigns the id
            return row.id

    def add_chunks(
        self,
        document_id: int,
        chunks: list[Chunk],
        vectors: list[list[float]],
        model_name: str,
    ) -> None:
        rows = [
            ChunkRow(
                document_id=document_id,
                page=c.page,
                chunk_index=c.index,
                text=c.text,
                embedding=v,
                embedding_model=model_name,
            )
            for c, v in zip(chunks, vectors, strict=True)
        ]
        with self._sessions.begin() as session:
            session.add_all(rows)

    def list_documents(self) -> list[tuple[int, str]]:
        stmt = select(DocumentRow.id, DocumentRow.filename).order_by(DocumentRow.id)
        with self._sessions() as session:
            return [(r.id, r.filename) for r in session.execute(stmt)]

    def search(
        self, query_vector: list[float], top_k: int, model_name: str
    ) -> list[SearchHit]:
        distance = ChunkRow.embedding.cosine_distance(query_vector)
        stmt = (
            select(
                DocumentRow.filename,
                ChunkRow.page,
                ChunkRow.text,
                distance.label("distance"),
            )
            .join(DocumentRow, DocumentRow.id == ChunkRow.document_id)
            .where(ChunkRow.embedding_model == model_name)
            .order_by(distance)
            .limit(top_k)
        )
        with self._sessions() as session:
            rows = session.execute(stmt).all()
        return [
            SearchHit(
                filename=r.filename,
                page=r.page,
                text=r.text,
                score=1.0 - float(r.distance),
            )
            for r in rows
        ]

    def close(self) -> None:
        self._engine.dispose()
