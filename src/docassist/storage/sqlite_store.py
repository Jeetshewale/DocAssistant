import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from docassist.documents.chunking import Chunk
from docassist.storage.base import SearchHit


class SQLiteStore:
    def __init__(self, db_path: str | Path = "docassist.db") -> None:
        # Servers may call the store from worker threads (MCP runs sync tools
        # in a thread pool). Allow that, and use a lock so only one thread
        # touches the connection at a time.
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._lock = threading.Lock()
        with self._lock:
            self._conn.execute("PRAGMA foreign_keys = ON")
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    filename TEXT NOT NULL,
                    uploaded_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS chunks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    document_id INTEGER NOT NULL REFERENCES documents(id),
                    page INTEGER NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    embedding BLOB NOT NULL,
                    embedding_model TEXT NOT NULL
                );
                """
            )

    def add_document(self, filename: str) -> int:
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO documents (filename, uploaded_at) VALUES (?, ?)",
                (filename, datetime.now(UTC).isoformat()),
            )
            self._conn.commit()
            return cur.lastrowid

    def add_chunks(
        self,
        document_id: int,
        chunks: list[Chunk],
        vectors: list[list[float]],
        model_name: str,
    ) -> None:
        rows = [
            (
                document_id,
                c.page,
                c.index,
                c.text,
                np.array(v, dtype="float32").tobytes(),
                model_name,
            )
            for c, v in zip(chunks, vectors, strict=True)
        ]
        with self._lock:
            self._conn.executemany(
                "INSERT INTO chunks (document_id, page, chunk_index, text, embedding,"
                " embedding_model) VALUES (?, ?, ?, ?, ?, ?)",
                rows,
            )
            self._conn.commit()

    def list_documents(self) -> list[tuple[int, str]]:
        with self._lock:
            cur = self._conn.execute("SELECT id, filename FROM documents ORDER BY id")
            return cur.fetchall()

    def search(
        self, query_vector: list[float], top_k: int, model_name: str
    ) -> list[SearchHit]:
        with self._lock:
            cur = self._conn.execute(
                "SELECT d.filename, c.page, c.text, c.embedding FROM chunks c"
                " JOIN documents d ON d.id = c.document_id"
                " WHERE c.embedding_model = ?",
                (model_name,),
            )
            rows = cur.fetchall()
        if not rows:
            return []
        matrix = np.vstack([np.frombuffer(r[3], dtype="float32") for r in rows])
        query = np.array(query_vector, dtype="float32")
        query = query / np.linalg.norm(query)
        matrix = matrix / np.linalg.norm(matrix, axis=1, keepdims=True)
        scores = matrix @ query
        best = np.argsort(scores)[::-1][:top_k]
        return [
            SearchHit(rows[i][0], rows[i][1], rows[i][2], float(scores[i]))
            for i in best
        ]

    def close(self) -> None:
        with self._lock:
            self._conn.close()
