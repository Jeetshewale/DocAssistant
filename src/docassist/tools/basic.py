import ast
import operator
from datetime import datetime

from docassist.agent.types import Tool

_BINARY = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}


def _eval(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if (
        isinstance(node, ast.Constant)
        and isinstance(node.value, int | float)
        and not isinstance(node.value, bool)
    ):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_eval(node.operand)
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("exponent too large")
        return _BINARY[type(node.op)](left, right)
    raise ValueError("unsupported expression")


def calculator(expression: str) -> str:
    tree = ast.parse(expression, mode="eval")
    return str(_eval(tree))


def current_time() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def word_count(text: str) -> str:
    return str(len(text.split()))


TOOLS: dict[str, Tool] = {
    t.name: t
    for t in [
        Tool(
            name="calculator",
            description=(
                "Evaluate an arithmetic expression using + - * / ** and numbers. "
                "Use this for any math instead of calculating yourself."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "e.g. '17 * 23'"}
                },
                "required": ["expression"],
            },
            func=calculator,
        ),
        Tool(
            name="current_time",
            description="Get the current local date and time as an ISO string.",
            parameters={"type": "object", "properties": {}},
            func=current_time,
        ),
        Tool(
            name="word_count",
            description="Count the number of words in a piece of text.",
            parameters={
                "type": "object",
                "properties": {"text": {"type": "string"}},
                "required": ["text"],
            },
            func=word_count,
        ),
    ]
}
