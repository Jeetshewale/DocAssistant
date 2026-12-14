import json
from typing import Any

from openai import OpenAI

from docassist.agent.types import Message, Tool, ToolCall


def to_openai_messages(
    history: list[Message], system_prompt: str = ""
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if system_prompt:
        out.append({"role": "system", "content": system_prompt})
    for m in history:
        if m.role == "user":
            out.append({"role": "user", "content": m.text})
        elif m.role == "assistant":
            entry: dict[str, Any] = {"role": "assistant", "content": m.text or None}
            if m.tool_calls:
                entry["tool_calls"] = [
                    {
                        "id": c.id,
                        "type": "function",
                        "function": {"name": c.name, "arguments": json.dumps(c.args)},
                    }
                    for c in m.tool_calls
                ]
            out.append(entry)
        elif m.role == "tool":
            out.extend(
                {"role": "tool", "tool_call_id": r.call_id, "content": r.output}
                for r in m.tool_results
            )
    return out


def to_openai_tools(tools: list[Tool]) -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description,
                "parameters": t.parameters,
            },
        }
        for t in tools
    ]


def _parse_args(raw: str | None) -> dict[str, Any]:
    try:
        args = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return {}  # the tool will report missing arguments back to the model
    return args if isinstance(args, dict) else {}


class OpenAICompatLLM:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        system_prompt: str = "",
        client: Any = None,
    ) -> None:
        self._client = client or OpenAI(base_url=base_url, api_key=api_key)
        self._model = model
        self._system_prompt = system_prompt

    def generate(self, history: list[Message], tools: list[Tool]) -> Message:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=to_openai_messages(history, self._system_prompt),
            tools=to_openai_tools(tools),
        )
        message = response.choices[0].message
        calls = [
            ToolCall(
                name=tc.function.name,
                args=_parse_args(tc.function.arguments),
                id=tc.id,
            )
            for tc in (message.tool_calls or [])
        ]
        text = "" if calls else (message.content or "")
        return Message(role="assistant", text=text, tool_calls=calls)
