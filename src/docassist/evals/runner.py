import json
import re
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from docassist.agent.loop import MaxStepsExceededError
from docassist.agent.service import ask
from docassist.agent.types import ToolCall
from docassist.guardrails.input import GuardrailViolation
from docassist.guardrails.output import extract_citations
from docassist.llm.base import LLM
from docassist.observability.tracing import Tracer, TraceRecord
from docassist.tools.registry import ToolContext

NOT_FOUND = "couldn't find"


@dataclass(frozen=True)
class Case:
    id: str
    question: str
    expected: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    expect_not_found: bool = False


@dataclass
class CaseResult:
    id: str
    answer: str
    outcome: str
    correct: bool
    retrieved: bool  # search returned a passage from an expected file
    cited: bool  # the answer cited an expected file
    duration_ms: int
    llm_calls: int
    tool_calls: int


def load_cases(path: Path) -> list[Case]:
    return [Case(**item) for item in json.loads(path.read_text(encoding="utf-8"))]


def _has_word(answer: str, text: str) -> bool:
    # \b = whole word, so "3" doesn't match "13".
    return re.search(rf"\b{re.escape(text)}\b", answer, re.IGNORECASE) is not None


def is_correct(case: Case, answer: str) -> bool:
    answer = answer.replace("\u2019", "'")  # models sometimes write a curly apostrophe
    if case.expect_not_found:
        return NOT_FOUND in answer.lower()
    return all(_has_word(answer, text) for text in case.expected)


def _from_sources(citations: set[tuple[str, int]], sources: list[str]) -> bool:
    return not sources or any(file in sources for file, _page in citations)


def run_case(
    case: Case, llm: LLM, ctx: ToolContext, role: str = "viewer"
) -> CaseResult:
    retrieved: set[tuple[str, int]] = set()
    records: list[TraceRecord] = []

    def on_tool_call(call: ToolCall, output: str) -> None:
        if call.name == "search_documents":
            retrieved.update(extract_citations(output))

    try:
        answer = ask(
            case.question,
            role,
            llm,
            ctx,
            on_tool_call=on_tool_call,
            tracer=Tracer(sink=records.append),
        )
    except (GuardrailViolation, MaxStepsExceededError) as exc:
        answer = f"[{type(exc).__name__}]"

    record = records[0]
    return CaseResult(
        id=case.id,
        answer=answer,
        outcome=record.outcome,
        correct=is_correct(case, answer),
        retrieved=_from_sources(retrieved, case.sources),
        cited=_from_sources(extract_citations(answer), case.sources),
        duration_ms=record.duration_ms,
        llm_calls=sum(s.kind == "llm" for s in record.steps),
        tool_calls=sum(s.kind == "tool" for s in record.steps),
    )


def _error_result(case: Case, exc: Exception) -> CaseResult:
    return CaseResult(
        case.id, f"[error] {exc}"[:300], "error", False, False, False, 0, 0, 0
    )


def _run_with_retry(case: Case, llm: LLM, ctx: ToolContext) -> CaseResult:
    """Run a case; on a rate-limit error wait a minute and try once more."""
    try:
        return run_case(case, llm, ctx)
    except Exception as exc:  # noqa: BLE001 - one failed case must not lose the whole run
        if "429" not in str(exc):
            return _error_result(case, exc)
    print(f"      rate limited on {case.id}, waiting 60 s and retrying once...")
    time.sleep(60)
    try:
        return run_case(case, llm, ctx)
    except Exception as exc:  # noqa: BLE001
        return _error_result(case, exc)


def run_evals(
    cases: list[Case], llm: LLM, ctx: ToolContext, delay: float = 0.0
) -> list[CaseResult]:
    results = []
    for i, case in enumerate(cases):
        if i and delay:
            time.sleep(delay)  # stay under the free-tier rate limit
        result = _run_with_retry(case, llm, ctx)
        mark = "PASS" if result.correct else "FAIL"
        preview = result.answer[:70].replace("\n", " ")
        print(f"{mark}  {case.id:<20} {result.duration_ms:>6} ms  {preview}")
        results.append(result)
    return results


def summarize(results: list[CaseResult]) -> dict[str, Any]:
    n = len(results) or 1
    return {
        "cases": len(results),
        "correct": round(sum(r.correct for r in results) / n, 2),
        "retrieved": round(sum(r.retrieved for r in results) / n, 2),
        "cited": round(sum(r.cited for r in results) / n, 2),
        "avg_ms": round(sum(r.duration_ms for r in results) / n),
        "avg_llm_calls": round(sum(r.llm_calls for r in results) / n, 1),
    }


def save_report(
    path: Path, config: dict[str, Any], results: list[CaseResult]
) -> dict[str, Any]:
    report = {
        "config": config,
        "summary": summarize(results),
        "results": [asdict(r) for r in results],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
