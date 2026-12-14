import pytest

from docassist.config import Settings
from docassist.llm.factory import build_llm


def _settings(backend: str, **extra) -> Settings:
    return Settings(
        _env_file=None,  # ignore the real .env in tests
        gemini_api_key="fake-key-for-tests",
        gemini_model="some-model",
        embedding_model="some-embedding-model",
        llm_backend=backend,
        **extra,
    )


def test_unknown_backend_is_rejected():
    with pytest.raises(ValueError, match="unknown LLM backend"):
        build_llm(_settings("nope"))


def test_gemini_backend_builds_without_network():
    llm = build_llm(_settings("gemini"), "be concise")
    assert hasattr(llm, "generate")


def test_compat_backend_requires_a_model():
    with pytest.raises(ValueError, match="COMPAT_MODEL"):
        build_llm(_settings("openai_compat"))


def test_compat_backend_builds_without_network():
    llm = build_llm(_settings("openai_compat", compat_model="some-local-model"))
    assert hasattr(llm, "generate")
