"""CPU embeddings via fastembed (ONNX runtime, no torch, no GPU).

BAAI/bge-small-en-v1.5 is ~130MB on disk and keeps RSS well under the
~1.5GB budget shared with other services on the box.
"""
from __future__ import annotations

from functools import lru_cache

from .config import settings

EMBED_DIM = 384


@lru_cache(maxsize=1)
def _model():
    from fastembed import TextEmbedding

    return TextEmbedding(model_name=settings.embed_model)


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    return [v.tolist() for v in _model().embed(texts)]


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]
