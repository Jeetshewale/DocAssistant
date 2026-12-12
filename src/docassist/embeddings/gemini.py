import time

import numpy as np
from google import genai
from google.genai import types
from google.genai.errors import ClientError


class GeminiEmbedder:
    def __init__(
        self,
        api_key: str,
        model: str,
        batch_size: int = 20,
        max_retries: int = 3,
    ) -> None:
        self._client = genai.Client(api_key=api_key)
        self.model_name = model
        self._batch_size = batch_size
        self._max_retries = max_retries
        self._uses_prefixes = "embedding-2" in model

    def _format(self, text: str, is_query: bool) -> str:
        if not self._uses_prefixes:
            return text
        if is_query:
            return f"task: search result | query: {text}"
        return f"title: none | text: {text}"

    def _embed_batch(self, texts: list[str], is_query: bool) -> list[list[float]]:
        config = None
        if not self._uses_prefixes:
            task = "RETRIEVAL_QUERY" if is_query else "RETRIEVAL_DOCUMENT"
            config = types.EmbedContentConfig(task_type=task)
        contents = [self._format(t, is_query) for t in texts]

        for attempt in range(self._max_retries):
            try:
                result = self._client.models.embed_content(
                    model=self.model_name, contents=contents, config=config
                )
                break
            except ClientError as exc:
                if exc.code == 429 and attempt < self._max_retries - 1:
                    time.sleep(5 * 2**attempt)  # wait, then retry
                    continue
                raise

        vectors = [list(e.values) for e in result.embeddings]
        if len(vectors) != len(texts):
            raise RuntimeError(f"expected {len(texts)} embeddings, got {len(vectors)}")
        return [(np.array(v) / np.linalg.norm(v)).tolist() for v in vectors]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        out: list[list[float]] = []
        for i in range(0, len(texts), self._batch_size):
            out.extend(self._embed_batch(texts[i : i + self._batch_size], False))
        return out

    def embed_query(self, text: str) -> list[float]:
        return self._embed_batch([text], True)[0]
