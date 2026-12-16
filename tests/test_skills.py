from pathlib import Path

import pytest

from docassist.agent.skills import SkillLibrary
from docassist.tools.registry import ToolContext, build_tools

REPO_SKILLS = Path(__file__).parent.parent / "skills"


def _write_skill(root: Path, name: str, description: str = "Does a thing.") -> Path:
    folder = root / name
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {description}\n---\n# Steps\nSECRET BODY\n",
        encoding="utf-8",
    )
    return folder


def test_catalog_shows_names_and_descriptions_but_not_bodies(tmp_path):
    _write_skill(tmp_path, "demo-skill", "Use for demos.")
    catalog = SkillLibrary(tmp_path).catalog()
    assert "demo-skill: Use for demos." in catalog
    assert "SECRET BODY" not in catalog


def test_load_returns_the_body(tmp_path):
    _write_skill(tmp_path, "demo-skill")
    assert "SECRET BODY" in SkillLibrary(tmp_path).load("demo-skill")


def test_unknown_skill_lists_the_available_ones(tmp_path):
    _write_skill(tmp_path, "demo-skill")
    with pytest.raises(ValueError, match="demo-skill"):
        SkillLibrary(tmp_path).load("nope")


def test_path_traversal_is_blocked(tmp_path):
    _write_skill(tmp_path, "demo-skill")
    secret = tmp_path / "secret.txt"
    secret.write_text("api key", encoding="utf-8")
    library = SkillLibrary(tmp_path)
    with pytest.raises(ValueError, match="inside"):
        library.read_file("demo-skill", "../secret.txt")
    with pytest.raises(ValueError, match="inside"):
        library.read_file("demo-skill", str(secret))


def test_reference_file_inside_the_skill_is_readable(tmp_path):
    folder = _write_skill(tmp_path, "demo-skill")
    (folder / "notes.md").write_text("extra notes", encoding="utf-8")
    assert SkillLibrary(tmp_path).read_file("demo-skill", "notes.md") == "extra notes"


def test_name_must_match_folder(tmp_path):
    folder = tmp_path / "folder-name"
    folder.mkdir()
    (folder / "SKILL.md").write_text(
        "---\nname: other-name\ndescription: x\n---\nbody", encoding="utf-8"
    )
    with pytest.raises(ValueError, match="match"):
        SkillLibrary(tmp_path)


def test_description_is_required(tmp_path):
    folder = tmp_path / "no-desc"
    folder.mkdir()
    (folder / "SKILL.md").write_text("---\nname: no-desc\n---\nbody", encoding="utf-8")
    with pytest.raises(ValueError, match="description"):
        SkillLibrary(tmp_path)


def test_repo_skills_are_valid_and_reachable_through_tools():
    library = SkillLibrary(REPO_SKILLS)
    assert {"policy-summary", "leave-calculator"} <= set(library.names())
    tools = build_tools(ToolContext(skills=library))
    body = tools["load_skill"].func(name="policy-summary")
    assert "search_documents" in body
    template = tools["read_skill_file"].func(name="policy-summary", path="template.md")
    assert "Not covered" in template
