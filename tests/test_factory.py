import pytest

from docassist.config import Settings
from docassist.llm.factory import build_llm


def _settings(backend: str) -> Settings:
    return Settings(
        _env_file=None,  # ignore the real .env in tests
        gemini_api_key="fake-key-for-tests",
        gemini_model="some-model",
        embedding_model="some-embedding-model",
        llm_backend=backend,
    )


def test_unknown_backend_is_rejected():
    with pytest.raises(ValueError, match="unknown LLM backend"):
        build_llm(_settings("nope"))


def test_gemini_backend_builds_without_network():
    llm = build_llm(_settings("gemini"), "be concise")
    assert hasattr(llm, "generate")
