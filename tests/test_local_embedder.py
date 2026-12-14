import numpy as np
import pytest

from docassist.config import Settings
from docassist.embeddings.factory import build_embedder
from docassist.embeddings.local import LocalEmbedder


class FakeSentenceModel:
    def encode(self, texts, normalize_embeddings=True):
        return np.array([[float(len(t)), 1.0, 0.0] for t in texts])


def test_local_embedder_returns_one_vector_per_text():
    embedder = LocalEmbedder("tiny", model_obj=FakeSentenceModel())
    vectors = embedder.embed_documents(["a", "bb"])
    assert len(vectors) == 2
    assert len(vectors[0]) == 3
    assert embedder.embed_query("abc") == [3.0, 1.0, 0.0]


def test_local_model_name_is_prefixed():
    embedder = LocalEmbedder("tiny", model_obj=FakeSentenceModel())
    assert embedder.model_name == "local:tiny"


def _settings(backend: str, **extra) -> Settings:
    return Settings(
        _env_file=None,
        gemini_api_key="fake-key-for-tests",
        gemini_model="some-model",
        embedding_model="some-embedding-model",
        embedding_backend=backend,
        **extra,
    )


def test_local_backend_requires_a_model_name():
    with pytest.raises(ValueError, match="LOCAL_EMBEDDING_MODEL"):
        build_embedder(_settings("local"))


def test_unknown_embedding_backend_is_rejected():
    with pytest.raises(ValueError, match="unknown embedding backend"):
        build_embedder(_settings("nope"))
