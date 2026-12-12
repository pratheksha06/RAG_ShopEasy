"""Sentence-Transformer embedding generator with singleton model loading."""

from __future__ import annotations

import logging
import threading
from typing import List, Optional

import numpy as np
from sentence_transformers import SentenceTransformer

from app.utils.config import settings

logger = logging.getLogger("shopeasy.rag.embedding")


class EmbeddingService:
    """Generates normalized dense embeddings using all-MiniLM-L6-v2."""

    def __init__(self, model_name: Optional[str] = None) -> None:
        self.model_name = model_name or settings.embedding_model_name
        self._model: Optional[SentenceTransformer] = None
        self._lock = threading.Lock()

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def _get_model(self) -> SentenceTransformer:
        if self._model is None:
            with self._lock:
                if self._model is None:
                    logger.info("Loading embedding model: %s", self.model_name)
                    self._model = SentenceTransformer(self.model_name)
                    logger.info("Embedding model loaded successfully.")
        return self._model

    def warmup(self) -> None:
        """Eagerly load the embedding model during application startup."""
        self._get_model()

    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """Encode a list of texts into L2-normalized float32 embeddings."""
        if not texts:
            return np.empty((0, 384), dtype=np.float32)
        model = self._get_model()
        vectors = model.encode(
            texts,
            batch_size=32,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return np.asarray(vectors, dtype=np.float32)

    def embed_query(self, query: str) -> np.ndarray:
        """Encode a single customer query into a 1D normalized float32 vector."""
        vectors = self.embed_texts([query])
        return vectors[0]


embedding_service = EmbeddingService()
