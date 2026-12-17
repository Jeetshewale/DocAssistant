import getpass
import os
import sys
from pathlib import Path

from mcp import StdioServerParameters

from docassist.agent.service import ask, build_system_prompt
from docassist.agent.skills import SkillLibrary
from docassist.agent.types import ToolCall
from docassist.auth.users import build_user_repository
from docassist.config import Settings, get_settings
from docassist.documents.ingest import ingest_file
from docassist.embeddings.factory import build_embedder
from docassist.guardrails.input import GuardrailViolation
from docassist.llm.factory import build_llm
from docassist.observability.logs import configure_logging
from docassist.observability.store import build_trace_repository
from docassist.observability.tracing import Tracer
from docassist.storage.base import Access
from docassist.storage.factory import build_store
from docassist.tools.mcp_client import MCPToolSource
from docassist.tools.registry import ToolContext

USAGE = (
    "Usage:\n"
    "  cli.py ingest FILE [FILE...]\n"
    "  cli.py create-user USERNAME ROLE\n"
    "  cli.py traces\n"
    '  cli.py "your question"'
)


def _log(call: ToolCall, output: str) -> None:
    print(f"[tool] {call.name}({call.args}) -> {output[:100]!r}")


def _show_traces(settings: Settings) -> None:
    traces = build_trace_repository(settings).recent(10)
    if not traces:
        print("no traces yet")
    for t in traces:
        print(
            f"{t.id[:8]}  {t.started_at:%Y-%m-%d %H:%M}  {t.outcome:<20}"
            f" {t.duration_ms:>6} ms  llm={t.llm_calls} tools={t.tool_calls}"
            f"  {t.question[:50]!r}"
        )


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit(USAGE)
    settings = get_settings()
    configure_logging(settings.log_level)

    if sys.argv[1] == "create-user":
        if len(sys.argv) != 4:
            raise SystemExit(USAGE)
        username, role = sys.argv[2], sys.argv[3]
        password = getpass.getpass("Password (at least 12 characters): ")
        user = build_user_repository(settings).create(username, password, role)
        print(f"created user {user.username!r} with role {user.role!r}")
        return

    if sys.argv[1] == "traces":
        _show_traces(settings)
        return

    store = build_store(settings)
    embedder = build_embedder(settings)

    if sys.argv[1] == "ingest":
        for name in sys.argv[2:]:
            doc_id = ingest_file(name, Path(name).name, embedder, store, shared=True)
            print(f"ingested {name} as document {doc_id}")
        store.close()
        return

    skills = SkillLibrary(settings.skills_dir)
    llm = build_llm(settings, build_system_prompt(skills))
    access = (
        Access.everything() if settings.cli_role == "admin" else Access.shared_only()
    )
    ctx = ToolContext(store=store, embedder=embedder, skills=skills, access=access)

    source = None
    extra_tools = {}
    if settings.mcp_server_command:
        params = StdioServerParameters(
            command=settings.mcp_server_command,
            args=settings.mcp_server_args,
            cwd=os.getcwd(),
        )
        source = MCPToolSource(params, prefix="ext", allowed=settings.mcp_allowed_tools)
        extra_tools = source.tools()

    tracer = Tracer(role=settings.cli_role, sink=build_trace_repository(settings).save)
    try:
        answer = ask(
            sys.argv[1],
            settings.cli_role,
            llm,
            ctx,
            extra_tools=extra_tools,
            on_tool_call=_log,
            tracer=tracer,
        )
        print(answer)
    except GuardrailViolation as exc:
        print(f"Blocked ({exc.code}): {exc}")
    finally:
        if source is not None:
            source.close()
        store.close()
    print(f"(trace {tracer.id[:8]}: {tracer.outcome}, {len(tracer.steps)} steps)")


if __name__ == "__main__":
    main()
