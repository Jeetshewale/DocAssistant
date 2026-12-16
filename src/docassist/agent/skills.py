import re
from dataclasses import dataclass
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MAX_DESCRIPTION = 1024
MAX_FILE_CHARS = 20_000


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    folder: Path


def _parse(text: str) -> tuple[dict[str, str], str]:
    """Split a SKILL.md into its frontmatter (key: value lines) and its body."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("SKILL.md must start with a '---' frontmatter block")
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        raise ValueError("the frontmatter block is not closed with '---'")
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip().strip('"')
    return meta, "\n".join(lines[end + 1 :]).strip()


class SkillLibrary:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).resolve()
        self._skills: dict[str, Skill] = {}
        if not self.root.is_dir():
            return
        for skill_md in sorted(self.root.glob("*/SKILL.md")):
            meta, _ = _parse(skill_md.read_text(encoding="utf-8"))
            name = meta.get("name", "")
            description = meta.get("description", "")
            folder = skill_md.parent.resolve()
            if not NAME_RE.fullmatch(name) or name != folder.name:
                raise ValueError(
                    f"{skill_md}: 'name' must be lowercase-with-dashes and match its folder"
                )
            if not description or len(description) > MAX_DESCRIPTION:
                raise ValueError(
                    f"{skill_md}: 'description' is required (max {MAX_DESCRIPTION} chars)"
                )
            self._skills[name] = Skill(name, description, folder)

    def names(self) -> list[str]:
        return list(self._skills)

    def catalog(self) -> str:
        """Level 1: one line per skill, for the system prompt."""
        if not self._skills:
            return ""
        lines = [f"- {s.name}: {s.description}" for s in self._skills.values()]
        return (
            "Available skills. Before doing a task that a skill covers, call "
            "load_skill with its name and follow the instructions:\n" + "\n".join(lines)
        )

    def _get(self, name: str) -> Skill:
        skill = self._skills.get(name)
        if skill is None:
            available = ", ".join(self._skills) or "none"
            raise ValueError(f"unknown skill {name!r}. Available: {available}")
        return skill

    def load(self, name: str) -> str:
        """Level 2: the full instructions."""
        skill = self._get(name)
        _, body = _parse((skill.folder / "SKILL.md").read_text(encoding="utf-8"))
        return body

    def read_file(self, name: str, relative_path: str) -> str:
        """Level 3: an extra file, which must stay inside the skill's folder."""
        skill = self._get(name)
        target = (skill.folder / relative_path).resolve()
        if not target.is_relative_to(skill.folder):
            raise ValueError("path must stay inside the skill's folder")
        if not target.is_file():
            raise ValueError(f"no such file in skill {name!r}: {relative_path}")
        return target.read_text(encoding="utf-8")[:MAX_FILE_CHARS]
