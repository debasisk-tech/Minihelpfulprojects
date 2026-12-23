"""Sentence Transformers embedding service with ONNX & Ollama fallbacks for Windows Smart App Control."""
from __future__ import annotations

import logging
from typing import Sequence

logger = logging.getLogger(__name__)

DEFAULT_EMBEDDING_MODEL = "all-MiniLM-L6-v2"


class EmbeddingServiceError(RuntimeError):
    """Raised when embedding model loading or encoding fails."""


class EmbeddingService:
    """Lazy-loading Sentence Transformers wrapper with ONNX all-MiniLM-L6-v2 fallback."""

    def __init__(self, model_name: str = DEFAULT_EMBEDDING_MODEL) -> None:
        self.model_name = model_name
        self._backend: str | None = None
        self._model = None

    def _load_model(self) -> None:
        if self._model is not None:
            return
        try:
            from sentence_transformers import SentenceTransformer

            logger.info("Loading SentenceTransformer model: %s", self.model_name)
            self._model = SentenceTransformer(self.model_name)
            self._backend = "sentence_transformers"
            return
        except Exception as st_exc:
            logger.warning("SentenceTransformer unavailable (%s); trying ONNX all-MiniLM-L6-v2.", st_exc)

        try:
            from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

            self._model = ONNXMiniLM_L6_V2()
            self._backend = "onnx_minilm"
            logger.info("Loaded ONNX all-MiniLM-L6-v2 embedding backend.")
            return
        except Exception as onnx_exc:
            raise EmbeddingServiceError(
                f"Failed to load SentenceTransformer or ONNX fallback: {onnx_exc}"
            ) from onnx_exc

    def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        """Encode a batch of strings into normalized float vectors."""
        if not texts:
            return []
        try:
            self._load_model()
            if self._backend == "sentence_transformers":
                vectors = self._model.encode(
                    list(texts), normalize_embeddings=True, show_progress_bar=False
                )
                return [v.tolist() for v in vectors]
            # ONNXMiniLM_L6_V2 returns list of numpy arrays or lists
            vectors = self._model(list(texts))
            return [list(map(float, v)) for v in vectors]
        except EmbeddingServiceError:
            raise
        except Exception as exc:
            raise EmbeddingServiceError(f"Failed to encode {len(texts)} texts: {exc}") from exc

    def embed_query(self, query: str) -> list[float]:
        """Encode a single search query into a normalized float vector."""
        return self.embed_texts([query])[0]
