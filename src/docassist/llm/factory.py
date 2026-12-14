from docassist.config import Settings
from docassist.llm.base import LLM


def build_llm(settings: Settings, system_prompt: str = "") -> LLM:
    backend = settings.llm_backend
    if backend == "gemini":
        from docassist.llm.gemini import GeminiLLM

        return GeminiLLM(
            api_key=settings.gemini_api_key.get_secret_value(),
            model=settings.gemini_model,
            system_prompt=system_prompt,
        )
    if backend == "openai_compat":
        from docassist.llm.openai_compat import OpenAICompatLLM

        if not settings.compat_model:
            raise ValueError("COMPAT_MODEL is required for the openai_compat backend")
        return OpenAICompatLLM(
            base_url=settings.compat_base_url,
            api_key=settings.compat_api_key.get_secret_value(),
            model=settings.compat_model,
            system_prompt=system_prompt,
        )
    raise ValueError(f"unknown LLM backend: {backend!r}")
