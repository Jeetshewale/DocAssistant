from google import genai
from google.genai import types

from docassist.agent.types import Message, Tool, ToolCall


def _to_content(msg: Message) -> types.Content:
    if msg.raw is not None:
        return msg.raw  # model turns: return exactly as received
    if msg.role == "user":
        return types.Content(role="user", parts=[types.Part(text=msg.text)])
    if msg.role == "tool":
        return types.Content(
            role="user",  # was "tool"
            parts=[
                types.Part.from_function_response(
                    name=r.name, response={"result": r.output}
                )
                for r in msg.tool_results
            ],
        )
    raise ValueError(f"cannot convert message with role {msg.role!r}")


class GeminiLLM:
    def __init__(self, api_key: str, model: str, system_prompt: str = "") -> None:
        self._client = genai.Client(api_key=api_key)
        self._model = model
        self._system_prompt = system_prompt

    def generate(self, history: list[Message], tools: list[Tool]) -> Message:
        declarations = [
            types.FunctionDeclaration(
                name=t.name, description=t.description, parameters=t.parameters
            )
            for t in tools
        ]
        config = types.GenerateContentConfig(
            system_instruction=self._system_prompt or None,
            tools=[types.Tool(function_declarations=declarations)],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(
                disable=True
            ),
        )
        response = self._client.models.generate_content(
            model=self._model,
            contents=[_to_content(m) for m in history],
            config=config,
        )
        calls = [
            ToolCall(name=fc.name, args=dict(fc.args or {}))
            for fc in (response.function_calls or [])
        ]
        text = "" if calls else (response.text or "")
        return Message(
            role="assistant",
            text=text,
            tool_calls=calls,
            raw=response.candidates[0].content,
        )
