import importlib
import inspect
import pkgutil
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, get_type_hints

from pydantic import BaseModel, create_model

from docassist.agent.skills import SkillLibrary
from docassist.agent.types import Risk, Tool
from docassist.embeddings.base import Embedder
from docassist.storage.base import Access, Store

DEFAULT_PACKAGE = "docassist.tools.builtin"


@dataclass
class ToolContext:
    """Things a tool may need. Injected by the registry, hidden from the model."""

    store: Store | None = None
    embedder: Embedder | None = None
    top_k: int = 4
    skills: SkillLibrary | None = None
    access: Access = field(default_factory=Access)


@dataclass
class _Registered:
    name: str
    description: str
    risk: Risk
    func: Callable[..., Any]
    model: type[BaseModel]
    needs_context: bool


def _clean(schema: Any) -> Any:
    """Drop the 'title' labels pydantic adds, which tool schemas don't need."""
    if isinstance(schema, dict):
        return {
            k: _clean(v)
            for k, v in schema.items()
            if not (k == "title" and isinstance(v, str))
        }
    if isinstance(schema, list):
        return [_clean(v) for v in schema]
    return schema


def _args_model(name: str, func: Callable[..., Any]) -> type[BaseModel]:
    hints = get_type_hints(func, include_extras=True)
    fields: dict[str, Any] = {}
    for pname, param in inspect.signature(func).parameters.items():
        if pname == "ctx":
            continue
        default = ... if param.default is inspect.Parameter.empty else param.default
        fields[pname] = (hints.get(pname, str), default)
    return create_model(f"{name}_args", **fields)


def _bind(reg: _Registered, ctx: ToolContext) -> Callable[..., Any]:
    def call(**kwargs: Any) -> Any:
        args = reg.model(**kwargs)  # validates and converts; raises if invalid
        values = {n: getattr(args, n) for n in reg.model.model_fields}
        if reg.needs_context:
            return reg.func(ctx, **values)
        return reg.func(**values)

    return call


class ToolRegistry:
    def __init__(self) -> None:
        self._items: dict[str, _Registered] = {}

    def tool(self, *, risk: Risk = "read", name: str | None = None):
        def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
            tool_name = name or func.__name__
            if tool_name in self._items:
                raise ValueError(f"duplicate tool name: {tool_name!r}")
            doc = inspect.getdoc(func)
            if not doc:
                raise ValueError(f"tool {tool_name!r} needs a docstring")
            params = list(inspect.signature(func).parameters)
            needs_context = "ctx" in params
            if needs_context and params[0] != "ctx":
                raise ValueError(
                    f"tool {tool_name!r}: 'ctx' must be the first parameter"
                )
            self._items[tool_name] = _Registered(
                name=tool_name,
                description=" ".join(doc.split()),
                risk=risk,
                func=func,
                model=_args_model(tool_name, func),
                needs_context=needs_context,
            )
            return func

        return decorator

    def build(self, ctx: ToolContext) -> dict[str, Tool]:
        return {
            r.name: Tool(
                name=r.name,
                description=r.description,
                parameters=_clean(r.model.model_json_schema()),
                func=_bind(r, ctx),
                risk=r.risk,
            )
            for r in self._items.values()
        }


registry = ToolRegistry()
tool = registry.tool


def discover(package: str = DEFAULT_PACKAGE) -> list[str]:
    """Import every module in the package, so their @tool decorators run."""
    pkg = importlib.import_module(package)
    loaded = []
    for info in pkgutil.iter_modules(pkg.__path__):
        importlib.import_module(f"{package}.{info.name}")
        loaded.append(info.name)
    return loaded


def build_tools(ctx: ToolContext) -> dict[str, Tool]:
    discover()
    return registry.build(ctx)
