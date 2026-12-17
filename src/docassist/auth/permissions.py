import logging
from dataclasses import replace
from typing import Any

from docassist.storage.base import Access
from docassist.agent.types import Risk, Tool

log = logging.getLogger("docassist.security")

ROLE_RISKS: dict[str, frozenset[Risk]] = {
    "admin": frozenset({"read", "write", "dangerous"}),
    "editor": frozenset({"read", "write"}),
    "viewer": frozenset({"read"}),
}


def is_allowed(role: str, risk: Risk) -> bool:
    # An unknown role gets an empty set: fail closed, never open.
    return risk in ROLE_RISKS.get(role, frozenset())


def guard_tool(tool: Tool, role: str) -> Tool:
    """Wrap a tool so the permission check runs before the function, every time."""

    def call(**kwargs: Any) -> Any:
        if not is_allowed(role, tool.risk):
            log.warning(
                "denied tool %s (risk=%s) for role %s", tool.name, tool.risk, role
            )
            raise PermissionError(f"role {role!r} may not use tool {tool.name!r}")
        return tool.func(**kwargs)

    return replace(tool, func=call)


def tools_for_role(tools: dict[str, Tool], role: str) -> dict[str, Tool]:
    """Layer 1: hide what the role may not use. Layer 2: guard what is left."""
    return {
        name: guard_tool(tool, role)
        for name, tool in tools.items()
        if is_allowed(role, tool.risk)
    }


def document_access(user_id: int, role: str) -> Access:
    """Admins read everything. Everyone else reads their own and shared documents."""
    return Access(user_id=user_id, see_all=role == "admin")
