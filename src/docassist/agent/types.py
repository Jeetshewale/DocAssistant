from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal

Risk = Literal["read", "write", "dangerous"]


@dataclass
class ToolCall:
    name: str
    args: dict[str, Any]
    id: str = ""


@dataclass
class ToolResult:
    name: str
    output: str
    call_id: str = ""


@dataclass
class Message:
    role: Literal["user", "assistant", "tool"]
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    tool_results: list[ToolResult] = field(default_factory=list)
    raw: Any = None  # the provider's original object, sent back unchanged


@dataclass
class Tool:
    name: str
    description: str
    parameters: dict[str, Any]  # JSON-schema style
    func: Callable[..., Any]
    risk: Risk = "read"
