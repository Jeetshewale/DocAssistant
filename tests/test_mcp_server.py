import re
import zlib
from pathlib import Path

import anyio
from mcp import Client

from docassist.documents.ingest import ingest_file
from docassist.mcp_server import create_server
from docassist.storage.sqlite_store import SQLiteStore
from docassist.tools.registry import ToolContext
from docassist.storage.base import Access

FIXTURES = Path(__file__).parent / "fixtures"


class FakeEmbedder:
    model_name = "fake"

    def _vec(self, text: str) -> list[float]:
        v = [0.0] * 256
        for word in re.findall(r"[a-z]+", text.lower()):
            v[zlib.crc32(word.encode()) % 256] += 1.0
        return v

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vec(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vec(text)


def _server():
    store, embedder = SQLiteStore(":memory:"), FakeEmbedder()
    ingest_file(FIXTURES / "sample.pdf", "sample.pdf", embedder, store)
    return create_server(
        ToolContext(store=store, embedder=embedder, top_k=1, access=Access.everything())
    )


def test_server_lists_search_tool():
    async def run():
        async with Client(_server()) as client:
            return await client.list_tools()

    result = anyio.run(run)
    tool = next(t for t in result.tools if t.name == "search_documents")
    assert "documents" in tool.description


def test_server_search_returns_cited_passage():
    async def run():
        async with Client(_server()) as client:
            return await client.call_tool(
                "search_documents", {"query": "sick leave doctor note"}
            )

    result = anyio.run(run)
    text = result.content[0].text
    assert "[sample.pdf p.2]" in text
