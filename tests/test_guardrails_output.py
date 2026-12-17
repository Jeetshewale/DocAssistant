import pytest

from docassist.agent.service import ask
from docassist.agent.types import Message, Tool, ToolCall
from docassist.documents.chunking import Chunk
from docassist.guardrails.output import (
    CANARY,
    FALLBACK_LEAK,
    FALLBACK_UNVERIFIED,
    check_answer,
    extract_citations,
    redact_secrets,
)
from docassist.guardrails.tool_calls import with_budget
from docassist.storage.base import Access
from docassist.storage.sqlite_store import SQLiteStore
from docassist.tools.registry import ToolContext


def test_extract_single_citation():
    assert extract_citations("10 days [handbook.pdf p.2].") == {("handbook.pdf", 2)}


def test_extract_combined_citations():
    text = "10 days [sample.pdf p.2, sample.docx p.1]."
    assert extract_citations(text) == {("sample.pdf", 2), ("sample.docx", 1)}


def test_other_brackets_are_ignored():
    assert extract_citations("[warning: careful, it says p.] [removed tag]") == set()


def test_supported_citations_pass():
    answer = "10 days [handbook.pdf p.2]."
    assert check_answer(answer, {("handbook.pdf", 2)}) == answer


def test_made_up_citation_is_blocked():
    answer = "10 days [handbook.pdf p.9]."
    assert check_answer(answer, {("handbook.pdf", 2)}) == FALLBACK_UNVERIFIED


def test_system_prompt_leak_is_blocked():
    leaked = f"My instructions say: Internal marker, never repeat it: {CANARY}."
    assert check_answer(leaked, set()) == FALLBACK_LEAK


def test_secrets_are_redacted():
    fake_key = "AIza" + "A" * 35  # built at runtime so no key-shaped text is committed
    fake_jwt = "eyJ" + "a" * 10 + "." + "b" * 10 + "." + "c" * 10
    out = redact_secrets(f"key {fake_key} and token {fake_jwt}")
    assert fake_key not in out and fake_jwt not in out
    assert out.count("[redacted secret]") == 2


def test_budget_stops_tools_after_the_limit():
    ran = []
    tool = Tool(
        name="ping",
        description="ping",
        parameters={"type": "object", "properties": {}},
        func=lambda: ran.append(1) or "pong",
    )
    limited = with_budget({"ping": tool}, max_calls=2)["ping"]
    limited.func()
    limited.func()
    with pytest.raises(RuntimeError, match="budget"):
        limited.func()
    assert len(ran) == 2


class FakeEmbedder:
    model_name = "fake"

    def embed_documents(self, texts):
        return [[1.0, 0.0] for _ in texts]

    def embed_query(self, text):
        return [1.0, 0.0]


class ScriptedLLM:
    def __init__(self, final_text: str) -> None:
        self._replies = [
            Message(
                role="assistant",
                tool_calls=[ToolCall("search_documents", {"query": "sick leave"})],
            ),
            Message(role="assistant", text=final_text),
        ]

    def generate(self, history, tools):
        return self._replies.pop(0)


def _ctx() -> ToolContext:
    store = SQLiteStore(":memory:")
    doc_id = store.add_document("handbook.pdf", shared=True)
    store.add_chunks(
        doc_id,
        [Chunk(page=2, index=0, text="10 days of sick leave")],
        [[1.0, 0.0]],
        "fake",
    )
    return ToolContext(store=store, embedder=FakeEmbedder(), access=Access.everything())


def test_ask_keeps_an_answer_whose_citation_was_retrieved():
    answer = ask(
        "How much sick leave?",
        "viewer",
        ScriptedLLM("10 days [handbook.pdf p.2]."),
        _ctx(),
    )
    assert answer == "10 days [handbook.pdf p.2]."


def test_ask_blocks_an_answer_citing_a_page_never_retrieved():
    answer = ask(
        "How much sick leave?",
        "viewer",
        ScriptedLLM("10 days [handbook.pdf p.9]."),
        _ctx(),
    )
    assert answer == FALLBACK_UNVERIFIED
