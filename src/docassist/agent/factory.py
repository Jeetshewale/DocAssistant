from docassist.agent.service import build_system_prompt
from docassist.agent.skills import SkillLibrary
from docassist.config import Settings
from docassist.llm.base import LLM
from docassist.llm.factory import build_llm


def build_agent_llm(settings: Settings, skills: SkillLibrary) -> LLM:
    """The one way to build the agent's model: always with the system prompt."""
    return build_llm(settings, build_system_prompt(skills))
