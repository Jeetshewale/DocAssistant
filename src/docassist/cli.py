import sys

from docassist.agent.gemini_llm import GeminiLLM
from docassist.agent.loop import run_agent
from docassist.agent.types import ToolCall
from docassist.config import get_settings
from docassist.tools.basic import TOOLS

SYSTEM_PROMPT = (
    "You are a helpful assistant. Use the provided tools for arithmetic, "
    "the current time and word counts. Be concise."
)


def _log(call: ToolCall, output: str) -> None:
    print(f"[tool] {call.name}({call.args}) -> {output}")


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit('Usage: python src/docassist/cli.py "your question"')
    settings = get_settings()
    llm = GeminiLLM(
        api_key=settings.gemini_api_key.get_secret_value(),
        model=settings.gemini_model,
        system_prompt=SYSTEM_PROMPT,
    )
    print(run_agent(sys.argv[1], llm, TOOLS, on_tool_call=_log))


if __name__ == "__main__":
    main()
