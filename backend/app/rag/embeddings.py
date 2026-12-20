"""Local embedding generation using lightweight ONNX Runtime (with SentenceTransformer fallback)."""

from functools import lru_cache
from typing import Any, List

from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

from app.config import get_settings


class EmbeddingService:
    """Wrapper for local, zero-cost embeddings (ONNX all-MiniLM-L6-v2 by default)."""

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        self._onnx_ef: ONNXMiniLM_L6_V2 | None = None
        self._st_model: Any = None

    @property
    def _use_onnx(self) -> bool:
        return self.model_name in (
            "sentence-transformers/all-MiniLM-L6-v2",
            "all-MiniLM-L6-v2",
            "onnx/all-MiniLM-L6-v2",
        )

    @property
    def onnx_ef(self) -> ONNXMiniLM_L6_V2:
        if self._onnx_ef is None:
            self._onnx_ef = ONNXMiniLM_L6_V2()
        return self._onnx_ef

    @property
    def st_model(self) -> Any:
        if self._st_model is None:
            from sentence_transformers import SentenceTransformer

            self._st_model = SentenceTransformer(self.model_name)
        return self._st_model

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Generate L2-normalized embeddings for a batch of texts."""
        if not texts:
            return []
        if self._use_onnx:
            vectors = self.onnx_ef(texts)
            return [[float(x) for x in vec] for vec in vectors]

        vectors = self.st_model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return [vec.tolist() for vec in vectors]

    def embed_query(self, query: str) -> List[float]:
        """Generate an L2-normalized embedding for a single search query."""
        return self.embed_texts([query])[0]


@lru_cache
def get_embedding_service() -> EmbeddingService:
    """Return a cached EmbeddingService instance configured from settings."""
    settings = get_settings()
    return EmbeddingService(model_name=settings.embedding_model)
