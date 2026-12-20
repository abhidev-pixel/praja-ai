"""Local embedding generation using Sentence Transformers (replaceable via config)."""

from functools import lru_cache
from typing import List

from sentence_transformers import SentenceTransformer

from app.config import get_settings


class EmbeddingService:
    """Wrapper around SentenceTransformer for local, zero-cost embeddings."""

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        self._model: SentenceTransformer | None = None

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Generate L2-normalized embeddings for a batch of texts."""
        if not texts:
            return []
        vectors = self.model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return [vec.tolist() for vec in vectors]

    def embed_query(self, query: str) -> List[float]:
        """Generate an L2-normalized embedding for a single search query."""
        vector = self.model.encode(
            query,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return vector.tolist()


@lru_cache
def get_embedding_service() -> EmbeddingService:
    """Return a cached EmbeddingService instance configured from settings."""
    settings = get_settings()
    return EmbeddingService(model_name=settings.embedding_model)
