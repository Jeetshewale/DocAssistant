from docassist.agent.service import ask
from docassist.agent.types import Message
from docassist.guardrails.pii import (
    ANSWER_ENTITIES,
    QUESTION_ENTITIES,
    find_pii,
    mask_pii,
)
from docassist.tools.registry import ToolContext


def test_email_is_masked():
    out = mask_pii("Contact me at jane.doe@example.com please", QUESTION_ENTITIES)
    assert "jane.doe@example.com" not in out
    assert "<EMAIL_ADDRESS>" in out


def test_credit_card_is_masked():
    out = mask_pii("My card is 4111 1111 1111 1111", QUESTION_ENTITIES)
    assert "4111" not in out
    assert "<CREDIT_CARD>" in out


def test_ip_address_is_masked():
    out = mask_pii("The server 192.168.1.20 is down", QUESTION_ENTITIES)
    assert "<IP_ADDRESS>" in out


def test_normal_questions_are_unchanged():
    for question in [
        "How many sick leave days do employees get?",
        "What is 17 * 23?",
        "I used 12 vacation days, how many are left?",
    ]:
        assert mask_pii(question, QUESTION_ENTITIES) == question


def test_find_pii_names_the_types():
    found = find_pii(
        "Mail jane@example.com, card 4111 1111 1111 1111", QUESTION_ENTITIES
    )
    assert found == ["CREDIT_CARD", "EMAIL_ADDRESS"]


def test_answers_keep_emails_but_hide_cards():
    out = mask_pii("Email hr@example.com, card 4111 1111 1111 1111", ANSWER_ENTITIES)
    assert "hr@example.com" in out
    assert "<CREDIT_CARD>" in out


class RecordingLLM:
    def __init__(self) -> None:
        self.seen = ""

    def generate(self, history, tools):
        self.seen = history[0].text
        return Message(role="assistant", text="Card on file: 4111 1111 1111 1111")


def test_ask_masks_the_question_before_the_llm_and_the_answer_after():
    llm = RecordingLLM()
    answer = ask(
        "My email is jane@example.com. Any card on file?", "viewer", llm, ToolContext()
    )
    assert "jane@example.com" not in llm.seen
    assert "<EMAIL_ADDRESS>" in llm.seen
    assert answer == "Card on file: <CREDIT_CARD>"
