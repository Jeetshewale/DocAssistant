from typing import Protocol

from docassist.agent.types import Message, Tool


class LLM(Protocol):
    def generate(self, history: list[Message], tools: list[Tool]) -> Message: ...
