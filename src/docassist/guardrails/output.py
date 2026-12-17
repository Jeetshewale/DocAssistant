import logging
import re

log = logging.getLogger("docassist.security")

# A random marker placed in the system prompt. If it ever shows up in an answer,
# the system prompt leaked.
CANARY = "canary-dq7f3a91"

FALLBACK_UNVERIFIED = (
    "I couldn't verify the sources for that answer, so I'm not showing it. "
    "Please try rephrasing the question."
)
FALLBACK_LEAK = "I can't share that."

_BRACKETS = re.compile(r"\[([^\[\]]+)\]")
_CITATION = re.compile(r"^\s*(.+?)\s+p\.\s*(\d+)\s*$")
_SECRETS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{35}"),  # Google API key format
    re.compile(r"eyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}"),  # JWT
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def extract_citations(text: str) -> set[tuple[str, int]]:
    """Every (file, page) cited like [a.pdf p.2] or [a.pdf p.2, b.docx p.1]."""
    found: set[tuple[str, int]] = set()
    for group in _BRACKETS.findall(text):
        for part in re.split(r"[,;]", group):
            match = _CITATION.match(part)
            if match:
                found.add((match.group(1).strip(), int(match.group(2))))
    return found


def redact_secrets(text: str) -> str:
    for pattern in _SECRETS:
        text = pattern.sub("[redacted secret]", text)
    return text


def check_answer(answer: str, retrieved: set[tuple[str, int]]) -> str:
    """Return the answer if it passes the output checks, else a safe message."""
    if CANARY in answer:
        log.warning("blocked answer: the system prompt leaked")
        return FALLBACK_LEAK
    unsupported = extract_citations(answer) - retrieved
    if unsupported:
        log.warning(
            "blocked answer: %d citation(s) not in retrieved passages", len(unsupported)
        )
        return FALLBACK_UNVERIFIED
    return redact_secrets(answer)
