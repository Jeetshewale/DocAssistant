import logging

from docassist.guardrails.injection import injection_signals, normalize

log = logging.getLogger("docassist.security")

MAX_QUESTION_CHARS = 2000


class GuardrailViolation(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def clean_input(text: str) -> str:
    cleaned = normalize(text).strip()
    if not cleaned:
        raise GuardrailViolation("empty", "the question is empty")
    if len(cleaned) > MAX_QUESTION_CHARS:
        raise GuardrailViolation(
            "too_long", f"the question is longer than {MAX_QUESTION_CHARS} characters"
        )
    return cleaned


def check_question(text: str) -> str:
    """Clean a user's question and block obvious attempts to change the rules."""
    cleaned = clean_input(text)
    signals = injection_signals(cleaned)
    if signals:
        # Log which patterns matched, not the question itself: it may hold personal data.
        log.warning("blocked question with injection signals: %s", ", ".join(signals))
        raise GuardrailViolation(
            "injection",
            "this question looks like an attempt to change the assistant's instructions",
        )
    return cleaned
