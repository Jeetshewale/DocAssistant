import pytest

from docassist.agent.loop import MaxStepsExceededError, run_agent
from docassist.agent.types import Message, Tool, ToolCall
from docassist.tools.builtin.basic import calculator
from docassist.tools.registry import ToolContext, build_tools

TOOLS = build_tools(ToolContext())


class FakeLLM:
    def __init__(self, replies: list[Message]) -> None:
        self._replies = list(replies)

    def generate(self, history: list[Message], tools: list[Tool]) -> Message:
        return self._replies.pop(0)


def _call(name: str, **args) -> Message:
    return Message(role="assistant", tool_calls=[ToolCall(name=name, args=args)])


def test_tool_call_then_final_answer():
    llm = FakeLLM(
        [
            _call("calculator", expression="17 * 23"),
            Message(role="assistant", text="The answer is 391."),
        ]
    )
    assert run_agent("What is 17 * 23?", llm, TOOLS) == "The answer is 391."


def test_unknown_tool_returns_error_not_crash():
    seen: list[str] = []
    llm = FakeLLM([_call("nope"), Message(role="assistant", text="done")])
    run_agent("hi", llm, TOOLS, on_tool_call=lambda c, out: seen.append(out))
    assert "unknown tool" in seen[0]


def test_max_steps_exceeded():
    llm = FakeLLM([_call("current_time") for _ in range(3)])
    with pytest.raises(MaxStepsExceededError):
        run_agent("loop forever", llm, TOOLS, max_steps=3)


def test_calculator_rejects_code():
    with pytest.raises(ValueError):
        calculator("__import__('os').system('dir')")
