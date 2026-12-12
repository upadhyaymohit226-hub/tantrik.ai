"""Lazy local sentence-transformer embeddings."""

from functools import lru_cache

import numpy as np

from genai.config import config


@lru_cache(maxsize=1)
def _load_model():
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise RuntimeError(
            "Sentence-transformers is not installed. Run `pip install -r requirements.txt`."
        ) from exc

    try:
        return SentenceTransformer(config.embed_model)
    except Exception as exc:
        raise RuntimeError(
            f"Could not load embedding model {config.embed_model!r}. "
            "Check your internet connection on first run, or set EMBED_MODEL in .env "
            "to a model already cached on this machine."
        ) from exc


def embed_texts(texts: list[str]) -> np.ndarray:
    if not texts:
        return np.empty((0, 0), dtype=np.float32)
    vectors = _load_model().encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return np.asarray(vectors, dtype=np.float32)