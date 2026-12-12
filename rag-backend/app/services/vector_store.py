"""Persistent FAISS vector store with clean document deletion and duplicate prevention."""

from __future__ import annotations

import json
import logging
import threading
from dataclasses import asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import faiss
import numpy as np

from app.models.schemas import DocumentMetadata
from app.services.document_processor import TextChunk
from app.utils.config import settings

logger = logging.getLogger("shopeasy.rag.vector_store")


class DuplicateDocumentError(ValueError):
    """Raised when attempting to ingest a duplicate policy document."""


class VectorStore:
    """Manages a persistent FAISS IndexFlatIP index alongside document & chunk metadata."""

    def __init__(self, index_dir: Optional[Path] = None, dimension: int = 384) -> None:
        self.index_dir = index_dir or settings.faiss_index_dir
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.dimension = dimension

        self.index_path = self.index_dir / "index.faiss"
        self.metadata_path = self.index_dir / "metadata.json"
        self.embeddings_path = self.index_dir / "embeddings.npy"

        self._lock = threading.RLock()
        self.documents: Dict[str, DocumentMetadata] = {}
        self.chunks: List[dict] = []
        self.embeddings: np.ndarray = np.empty((0, self.dimension), dtype=np.float32)
        self.index: faiss.IndexFlatIP = faiss.IndexFlatIP(self.dimension)

        self._load()

    def _load(self) -> None:
        with self._lock:
            if not self.metadata_path.exists():
                self._reset_empty()
                return

            try:
                raw = json.loads(self.metadata_path.read_text(encoding="utf-8"))
                self.documents = {
                    doc_id: DocumentMetadata(**doc_data)
                    for doc_id, doc_data in raw.get("documents", {}).items()
                }
                self.chunks = raw.get("chunks", [])

                if self.embeddings_path.exists():
                    loaded_emb = np.load(self.embeddings_path)
                    self.embeddings = np.asarray(loaded_emb, dtype=np.float32)
                else:
                    self.embeddings = np.empty((0, self.dimension), dtype=np.float32)

                if self.index_path.exists() and len(self.chunks) > 0:
                    self.index = faiss.read_index(str(self.index_path))
                else:
                    self._rebuild_index_unlocked()

                if self.index.ntotal != len(self.chunks):
                    logger.warning(
                        "FAISS index count (%d) != chunk count (%d); rebuilding index.",
                        self.index.ntotal,
                        len(self.chunks),
                    )
                    self._rebuild_index_unlocked()
                    self._persist_unlocked()

                logger.info(
                    "Loaded FAISS vector store: %d documents, %d chunks.",
                    len(self.documents),
                    len(self.chunks),
                )
            except Exception as exc:
                logger.exception("Failed to load vector store, resetting empty: %s", exc)
                self._reset_empty()

    def _reset_empty(self) -> None:
        self.documents = {}
        self.chunks = []
        self.embeddings = np.empty((0, self.dimension), dtype=np.float32)
        self.index = faiss.IndexFlatIP(self.dimension)

    def _rebuild_index_unlocked(self) -> None:
        self.index = faiss.IndexFlatIP(self.dimension)
        if len(self.embeddings) > 0:
            self.index.add(np.ascontiguousarray(self.embeddings, dtype=np.float32))

    def _persist_unlocked(self) -> None:
        faiss.write_index(self.index, str(self.index_path))
        np.save(self.embeddings_path, self.embeddings)
        payload = {
            "documents": {
                doc_id: doc.model_dump() for doc_id, doc in self.documents.items()
            },
            "chunks": self.chunks,
        }
        tmp_path = self.metadata_path.with_suffix(".json.tmp")
        tmp_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        tmp_path.replace(self.metadata_path)

    def check_duplicate(self, filename: str, file_hash: str) -> None:
        """Raise DuplicateDocumentError if the same content hash or active filename exists."""
        with self._lock:
            normalized_name = filename.strip().lower()
            for existing in self.documents.values():
                if existing.file_hash == file_hash:
                    raise DuplicateDocumentError(
                        f"Duplicate document content detected (already uploaded as '{existing.filename}')."
                    )
                if existing.filename.strip().lower() == normalized_name:
                    raise DuplicateDocumentError(
                        f"A document named '{existing.filename}' is already uploaded. "
                        "Delete the existing document first to replace it."
                    )

    def add_document(
        self,
        document: DocumentMetadata,
        chunks: List[TextChunk],
        embeddings: np.ndarray,
    ) -> DocumentMetadata:
        """Add a document's chunks and embeddings to FAISS and persist to disk."""
        with self._lock:
            self.check_duplicate(document.filename, document.file_hash)
            if len(chunks) != len(embeddings):
                raise ValueError("Chunk count and embedding count must match.")

            emb_array = np.ascontiguousarray(embeddings, dtype=np.float32)
            self.index.add(emb_array)

            if len(self.embeddings) == 0:
                self.embeddings = emb_array
            else:
                self.embeddings = np.vstack([self.embeddings, emb_array])

            self.chunks.extend([asdict(chunk) for chunk in chunks])
            self.documents[document.document_id] = document
            self._persist_unlocked()
            logger.info(
                "Indexed document '%s' (%s) with %d chunks.",
                document.filename,
                document.document_id,
                len(chunks),
            )
            return document

    def list_documents(self) -> List[DocumentMetadata]:
        """Return all indexed documents sorted newest first."""
        with self._lock:
            return sorted(
                self.documents.values(),
                key=lambda d: d.uploaded_at,
                reverse=True,
            )

    def get_document(self, document_id: str) -> Optional[DocumentMetadata]:
        with self._lock:
            return self.documents.get(document_id)

    def delete_document(self, document_id: str) -> Optional[DocumentMetadata]:
        """Remove a document and rebuild the FAISS index without its vectors."""
        with self._lock:
            removed = self.documents.pop(document_id, None)
            if removed is None:
                return None

            keep_indices = [
                idx
                for idx, chunk in enumerate(self.chunks)
                if chunk.get("document_id") != document_id
            ]
            self.chunks = [self.chunks[idx] for idx in keep_indices]
            if keep_indices and len(self.embeddings) > 0:
                self.embeddings = np.ascontiguousarray(
                    self.embeddings[keep_indices], dtype=np.float32
                )
            else:
                self.embeddings = np.empty((0, self.dimension), dtype=np.float32)

            self._rebuild_index_unlocked()
            self._persist_unlocked()
            logger.info(
                "Deleted document '%s' (%s); remaining=%d docs, %d chunks.",
                removed.filename,
                document_id,
                len(self.documents),
                len(self.chunks),
            )
            return removed

    def search(
        self, query_embedding: np.ndarray, top_k: int = 5
    ) -> List[Tuple[dict, float]]:
        """Search FAISS for top_k chunks and return (chunk_metadata, score) pairs."""
        with self._lock:
            if self.index.ntotal == 0 or len(self.chunks) == 0:
                return []

            k = min(top_k, self.index.ntotal)
            query_vec = np.ascontiguousarray(
                query_embedding.reshape(1, -1), dtype=np.float32
            )
            scores, indices = self.index.search(query_vec, k)
            results: List[Tuple[dict, float]] = []
            for idx, score in zip(indices[0], scores[0]):
                if idx < 0 or idx >= len(self.chunks):
                    continue
                results.append((self.chunks[idx], float(score)))
            return results

    @property
    def total_chunks(self) -> int:
        with self._lock:
            return len(self.chunks)

    @property
    def total_documents(self) -> int:
        with self._lock:
            return len(self.documents)


vector_store = VectorStore()
