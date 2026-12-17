import logging
from dataclasses import replace
from typing import Any

from docassist.agent.types import Tool

log = logging.getLogger("docassist.security")

MAX_TOOL_CALLS = 8


def with_budget(
    tools: dict[str, Tool], max_calls: int = MAX_TOOL_CALLS
) -> dict[str, Tool]:
    """Wrap tools so that, together, they can run at most max_calls times."""
    used = 0

    def guard(tool: Tool) -> Tool:
        def call(**kwargs: Any) -> Any:
            nonlocal used
            if used >= max_calls:
                log.warning("tool budget of %d calls used up", max_calls)
                raise RuntimeError(
                    f"tool budget used up ({max_calls} calls); answer with what you have"
                )
            used += 1
            return tool.func(**kwargs)

        return replace(tool, func=call)

    return {name: guard(tool) for name, tool in tools.items()}
