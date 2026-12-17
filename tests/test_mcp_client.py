import re
import zlib
from pathlib import Path

import pytest

from docassist.documents.ingest import ingest_file
from docassist.mcp_server import create_server
from docassist.storage.sqlite_store import SQLiteStore
from docassist.tools.mcp_client import MCPToolSource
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


@pytest.fixture
def server():
    store, embedder = SQLiteStore(":memory:"), FakeEmbedder()
    ingest_file(FIXTURES / "sample.pdf", "sample.pdf", embedder, store)
    return create_server(
        ToolContext(store=store, embedder=embedder, top_k=1, access=Access.everything())
    )


def test_allowed_tool_is_exposed_with_prefix_and_label(server):
    source = MCPToolSource(server, prefix="ext", allowed=["search_documents"])
    try:
        tools = source.tools()
        assert list(tools) == ["ext_search_documents"]
        tool = tools["ext_search_documents"]
        assert tool.description.startswith("[External MCP tool")
        assert tool.risk == "write"
        out = tool.func(query="sick leave doctor note")
        assert "untrusted data" in out
        assert "[sample.pdf p.2]" in out
    finally:
        source.close()


def test_tools_not_on_the_allow_list_are_hidden(server):
    source = MCPToolSource(server, prefix="ext", allowed=[])
    try:
        assert source.tools() == {}
    finally:
        source.close()
