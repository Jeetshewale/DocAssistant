from typing import Annotated

import pytest
from pydantic import Field, ValidationError

from docassist.tools.registry import ToolContext, ToolRegistry, build_tools


def test_schema_is_built_from_type_hints():
    reg = ToolRegistry()

    @reg.tool()
    def add(a: int, b: int = 2) -> str:
        """Add two numbers."""
        return str(a + b)

    tool = reg.build(ToolContext())["add"]
    assert tool.description == "Add two numbers."
    assert tool.parameters["properties"]["a"]["type"] == "integer"
    assert tool.parameters["required"] == ["a"]
    assert "title" not in tool.parameters
    assert tool.func(a=1) == "3"


def test_bad_arguments_are_rejected_before_the_function_runs():
    reg = ToolRegistry()
    calls = []

    @reg.tool()
    def add(a: int) -> str:
        """Add."""
        calls.append(a)
        return "x"

    with pytest.raises(ValidationError):
        reg.build(ToolContext())["add"].func(a="not a number")
    assert calls == []


def test_duplicate_names_are_rejected():
    reg = ToolRegistry()

    @reg.tool()
    def a() -> str:
        """A."""
        return "a"

    with pytest.raises(ValueError, match="duplicate"):

        @reg.tool(name="a")
        def other() -> str:
            """Other."""
            return "b"


def test_docstring_is_required():
    reg = ToolRegistry()
    with pytest.raises(ValueError, match="docstring"):

        @reg.tool()
        def nodoc() -> str:
            return "x"


def test_ctx_is_injected_and_hidden_from_the_schema():
    reg = ToolRegistry()

    @reg.tool()
    def top(ctx: ToolContext, q: Annotated[str, Field(description="query")]) -> str:
        """Return the query and top_k."""
        return f"{q}:{ctx.top_k}"

    tool = reg.build(ToolContext(top_k=7))["top"]
    assert "ctx" not in tool.parameters["properties"]
    assert tool.parameters["properties"]["q"]["description"] == "query"
    assert tool.func(q="hi") == "hi:7"


def test_risk_label_is_recorded():
    reg = ToolRegistry()

    @reg.tool(risk="dangerous")
    def wipe() -> str:
        """Wipe."""
        return "done"

    assert reg.build(ToolContext())["wipe"].risk == "dangerous"


def test_builtin_tools_are_auto_discovered():
    names = set(build_tools(ToolContext()))
    assert {"calculator", "current_time", "word_count", "search_documents"} <= names


def test_search_tool_without_a_store_reports_an_error():
    tool = build_tools(ToolContext())["search_documents"]
    with pytest.raises(RuntimeError):
        tool.func(query="x")
