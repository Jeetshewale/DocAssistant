from mcp.server import MCPServer

from docassist.config import get_settings
from docassist.embeddings.factory import build_embedder
from docassist.storage.base import Access
from docassist.storage.factory import build_store
from docassist.tools.registry import ToolContext, build_tools


def create_server(ctx: ToolContext) -> MCPServer:
    """Build an MCP server that exposes the read-only document tools."""
    tools = build_tools(ctx)
    server = MCPServer("docassist")

    @server.tool()
    def search_documents(query: str) -> str:
        """Search the user's uploaded documents and return the most relevant
        passages, each labelled with its file name and page."""
        return tools["search_documents"].func(query=query)

    return server


def main() -> None:
    settings = get_settings()
    ctx = ToolContext(
        store=build_store(settings),
        embedder=build_embedder(settings),
        access=Access.shared_only(),
    )
    create_server(ctx).run()  # stdio transport: talks over stdin and stdout


if __name__ == "__main__":
    main()
