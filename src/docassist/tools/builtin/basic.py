import ast
import operator
from datetime import datetime
from typing import Annotated

from pydantic import Field

from docassist.tools.registry import tool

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


@tool()
def calculator(
    expression: Annotated[
        str, Field(description="Arithmetic expression, e.g. '17 * 23'")
    ],
) -> str:
    """Evaluate an arithmetic expression using + - * / ** and numbers.
    Use this for any math instead of calculating yourself."""
    tree = ast.parse(expression, mode="eval")
    return str(_eval(tree))


@tool()
def current_time() -> str:
    """Get the current local date and time, including the weekday."""
    return datetime.now().astimezone().strftime("%A, %Y-%m-%d %H:%M:%S %z")


@tool(risk="write")
def word_count(text: str) -> str:
    """Count the number of words in a piece of text."""
    return str(len(text.split()))
