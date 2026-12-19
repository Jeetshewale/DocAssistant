import json
from pathlib import Path

from docassist.agent.types import Message
from docassist.evals.runner import Case, CaseResult, is_correct, run_case, summarize
from docassist.tools.registry import ToolContext


class FixedLLM:
    def __init__(self, text: str) -> None:
        self.text = text

    def generate(self, history, tools):
        return Message(role="assistant", text=self.text)


def test_expected_facts_must_be_whole_words():
    case = Case(id="x", question="q", expected=["3"])
    assert is_correct(case, "You need a note after 3 days.")
    assert not is_correct(case, "You need a note after 13 days.")


def test_not_found_accepts_a_curly_apostrophe():
    case = Case(id="x", question="q", expect_not_found=True)
    assert is_correct(case, "I couldn\u2019t find that in the documents.")
    assert not is_correct(case, "Parking is free for everyone.")


def test_run_case_scores_answer_and_steps():
    case = Case(
        id="x",
        question="How many vacation days?",
        expected=["20"],
        sources=["sample.pdf"],
    )
    result = run_case(case, FixedLLM("Employees get 20 days."), ToolContext())
    assert result.correct
    assert not result.retrieved  # the model never searched
    assert result.llm_calls == 1 and result.tool_calls == 0


def test_summarize_gives_rates():
    def make(ok: bool) -> CaseResult:
        return CaseResult("x", "a", "answered", ok, ok, ok, 100, 2, 1)

    summary = summarize([make(True), make(True), make(False), make(True)])
    assert summary["correct"] == 0.75 and summary["avg_ms"] == 100


def test_cases_file_is_valid():
    data = json.loads(Path("evals/cases.json").read_text(encoding="utf-8"))
    ids = [c["id"] for c in data]
    assert len(ids) == len(set(ids))
    for case in data:
        assert case.get("expected") or case.get("expect_not_found")
