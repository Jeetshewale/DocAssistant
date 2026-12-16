from docassist.agent.skills import SkillLibrary
from docassist.tools.registry import ToolContext, tool


def _library(ctx: ToolContext) -> SkillLibrary:
    if ctx.skills is None:
        raise RuntimeError("no skills are configured")
    return ctx.skills


@tool()
def load_skill(ctx: ToolContext, name: str) -> str:
    """Load the full step-by-step instructions of a skill listed under
    'Available skills'. Call this before doing a task that a skill covers."""
    return _library(ctx).load(name)


@tool()
def read_skill_file(ctx: ToolContext, name: str, path: str) -> str:
    """Read an extra reference file that a skill's instructions point to,
    given the skill name and the file's path inside the skill folder."""
    return _library(ctx).read_file(name, path)
