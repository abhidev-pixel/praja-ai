"""Embedding generation: local ONNX/SentenceTransformer or Gemini API for low-RAM hosting."""

import math
from functools import lru_cache
from typing import Any, List

from app.config import get_settings


def _l2_normalize(vec: List[float]) -> List[float]:
    norm = math.sqrt(sum(x * x for x in vec))
    if norm == 0.0:
        return vec
    return [x / norm for x in vec]


class EmbeddingService:
    """Replaceable embedding service supporting local ONNX, SentenceTransformer, and Gemini."""

    def __init__(self, model_name: str, gemini_api_key: str = "") -> None:
        self.model_name = model_name
        self.gemini_api_key = gemini_api_key.strip()
        self._onnx_ef: Any = None
        self._st_model: Any = None
        self._genai_client: Any = None

    @property
    def _use_gemini(self) -> bool:
        return self.model_name.startswith("gemini-embedding")

    @property
    def _use_onnx(self) -> bool:
        return self.model_name in (
            "sentence-transformers/all-MiniLM-L6-v2",
            "all-MiniLM-L6-v2",
            "onnx/all-MiniLM-L6-v2",
        )

    @property
    def onnx_ef(self) -> Any:
        if self._onnx_ef is None:
            from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

            self._onnx_ef = ONNXMiniLM_L6_V2()
        return self._onnx_ef

    @property
    def st_model(self) -> Any:
        if self._st_model is None:
            from sentence_transformers import SentenceTransformer

            self._st_model = SentenceTransformer(self.model_name)
        return self._st_model

    @property
    def genai_client(self) -> Any:
        if self._genai_client is None:
            from google import genai

            self._genai_client = genai.Client(api_key=self.gemini_api_key)
        return self._genai_client

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Generate L2-normalized embeddings for a batch of texts."""
        if not texts:
            return []

        if self._use_gemini:
            from google.genai import types

            result = self.genai_client.models.embed_content(
                model=self.model_name,
                contents=texts,
                config=types.EmbedContentConfig(output_dimensionality=768),
            )
            return [_l2_normalize(list(emb.values)) for emb in result.embeddings]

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
    return EmbeddingService(
        model_name=settings.embedding_model,
        gemini_api_key=settings.gemini_api_key,
    )
