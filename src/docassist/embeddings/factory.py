from docassist.config import Settings
from docassist.embeddings.base import Embedder


def build_embedder(settings: Settings) -> Embedder:
    backend = settings.embedding_backend
    if backend == "gemini":
        from docassist.embeddings.gemini import GeminiEmbedder

        return GeminiEmbedder(
            settings.gemini_api_key.get_secret_value(), settings.embedding_model
        )
    if backend == "local":
        from docassist.embeddings.local import LocalEmbedder

        if not settings.local_embedding_model:
            raise ValueError(
                "LOCAL_EMBEDDING_MODEL is required for the local embedding backend"
            )
        return LocalEmbedder(settings.local_embedding_model)
    raise ValueError(f"unknown embedding backend: {backend!r}")
