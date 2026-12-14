from typing import Any


class LocalEmbedder:
    def __init__(self, model: str, model_obj: Any = None) -> None:
        if model_obj is None:
            from sentence_transformers import SentenceTransformer

            model_obj = SentenceTransformer(model)
        self._model = model_obj
        self.model_name = f"local:{model}"

    def _encode(self, texts: list[str]) -> list[list[float]]:
        vectors = self._model.encode(texts, normalize_embeddings=True)
        return [v.tolist() for v in vectors]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._encode(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._encode([text])[0]
