import json
from types import SimpleNamespace as NS

from docassist.agent.types import Message, ToolCall, ToolResult
from docassist.llm.openai_compat import OpenAICompatLLM, to_openai_messages
from docassist.tools.registry import ToolContext, build_tools

TOOLS = build_tools(ToolContext())


class FakeCompletions:
    def __init__(self, message):
        self._message = message

    def create(self, **kwargs):
        return NS(choices=[NS(message=self._message)])


def _llm(message) -> OpenAICompatLLM:
    client = NS(chat=NS(completions=FakeCompletions(message)))
    return OpenAICompatLLM("http://unused", "unused", "m", client=client)


def _tool_call(arguments: str):
    return NS(id="call_1", function=NS(name="calculator", arguments=arguments))


def test_history_is_converted_with_matching_ids():
    history = [
        Message(role="user", text="2+2?"),
        Message(
            role="assistant",
            tool_calls=[ToolCall("calculator", {"expression": "2+2"}, id="call_1")],
        ),
        Message(
            role="tool",
            tool_results=[ToolResult("calculator", "4", call_id="call_1")],
        ),
    ]
    out = to_openai_messages(history, "be brief")
    assert [m["role"] for m in out] == ["system", "user", "assistant", "tool"]
    call = out[2]["tool_calls"][0]
    assert call["id"] == "call_1"
    assert json.loads(call["function"]["arguments"]) == {"expression": "2+2"}
    assert out[3]["tool_call_id"] == "call_1"


def test_tool_call_response_is_parsed():
    message = NS(content=None, tool_calls=[_tool_call('{"expression": "17 * 23"}')])
    reply = _llm(message).generate(
        [Message(role="user", text="x")], list(TOOLS.values())
    )
    assert reply.tool_calls[0].name == "calculator"
    assert reply.tool_calls[0].args == {"expression": "17 * 23"}
    assert reply.tool_calls[0].id == "call_1"


def test_plain_text_response():
    reply = _llm(NS(content="hello", tool_calls=None)).generate(
        [Message(role="user", text="x")], list(TOOLS.values())
    )
    assert reply.text == "hello"
    assert reply.tool_calls == []


def test_broken_json_arguments_become_empty_args():
    message = NS(content=None, tool_calls=[_tool_call("{not json")])
    reply = _llm(message).generate(
        [Message(role="user", text="x")], list(TOOLS.values())
    )
    assert reply.tool_calls[0].args == {}
