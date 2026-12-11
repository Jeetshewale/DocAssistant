from collections.abc import Callable
from typing import Protocol

from docassist.agent.types import Message, Tool, ToolCall, ToolResult


class LLM(Protocol):
    def generate(self, history: list[Message], tools: list[Tool]) -> Message: ...


class MaxStepsExceededError(Exception):
    pass


def execute_tool(call: ToolCall, tools: dict[str, Tool]) -> str:
    tool = tools.get(call.name)
    if tool is None:
        return f"Error: unknown tool '{call.name}'"
    try:
        return str(tool.func(**call.args))
    except Exception as exc:  # noqa: BLE001 - tool errors are returned to the model
        return f"Error: {exc}"


def run_agent(
    question: str,
    llm: LLM,
    tools: dict[str, Tool],
    max_steps: int = 5,
    on_tool_call: Callable[[ToolCall, str], None] | None = None,
) -> str:
    history = [Message(role="user", text=question)]
    for _ in range(max_steps):
        reply = llm.generate(history, list(tools.values()))
        history.append(reply)
        if not reply.tool_calls:
            return reply.text
        results = []
        for call in reply.tool_calls:
            output = execute_tool(call, tools)
            if on_tool_call:
                on_tool_call(call, output)
            results.append(ToolResult(name=call.name, output=output))
        history.append(Message(role="tool", tool_results=results))
    raise MaxStepsExceededError(f"agent did not finish in {max_steps} steps")
