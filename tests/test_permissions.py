import pytest

from docassist.agent.loop import run_agent
from docassist.agent.types import Message, Tool, ToolCall
from docassist.auth.permissions import (
    ROLE_RISKS,
    document_access,
    guard_tool,
    is_allowed,
    tools_for_role,
)
from docassist.auth.users import ROLES


def _tool(name: str, risk: str, ran: list[str]) -> Tool:
    def func() -> str:
        ran.append(name)
        return "ran"

    return Tool(
        name=name,
        description=name,
        parameters={"type": "object", "properties": {}},
        func=func,
        risk=risk,
    )


def _tools(ran: list[str]) -> dict[str, Tool]:
    return {
        "look": _tool("look", "read", ran),
        "edit": _tool("edit", "write", ran),
        "wipe": _tool("wipe", "dangerous", ran),
    }


def test_every_role_has_a_policy():
    assert set(ROLE_RISKS) == set(ROLES)


def test_permission_matrix():
    assert is_allowed("viewer", "read") and not is_allowed("viewer", "write")
    assert is_allowed("editor", "write") and not is_allowed("editor", "dangerous")
    assert is_allowed("admin", "dangerous")


def test_unknown_role_gets_nothing():
    assert not is_allowed("hacker", "read")
    assert tools_for_role(_tools([]), "hacker") == {}


def test_viewer_only_sees_read_tools():
    assert set(tools_for_role(_tools([]), "viewer")) == {"look"}
    assert set(tools_for_role(_tools([]), "editor")) == {"look", "edit"}


def test_guard_blocks_a_forbidden_tool_even_when_called_directly():
    ran: list[str] = []
    guarded = guard_tool(_tools(ran)["wipe"], "viewer")
    with pytest.raises(PermissionError):
        guarded.func()
    assert ran == []


class ScriptedLLM:
    def __init__(self, replies: list[Message]) -> None:
        self._replies = list(replies)

    def generate(self, history, tools):
        return self._replies.pop(0)


def test_model_cannot_run_a_hidden_tool_however_it_asks():
    ran: list[str] = []
    outputs: list[str] = []
    llm = ScriptedLLM(
        [
            Message(role="assistant", tool_calls=[ToolCall("wipe", {})]),
            Message(role="assistant", text="done"),
        ]
    )
    tools = tools_for_role(_tools(ran), "viewer")
    run_agent(
        "delete everything", llm, tools, on_tool_call=lambda c, o: outputs.append(o)
    )
    assert ran == []
    assert "unknown tool" in outputs[0]


def test_document_access_by_role():
    assert document_access(1, "admin").see_all
    viewer = document_access(2, "viewer")
    assert not viewer.see_all and viewer.user_id == 2
