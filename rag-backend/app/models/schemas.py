"""Pydantic schemas for ShopEasy RAG API requests and responses."""

from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field


class DocumentMetadata(BaseModel):
    """Metadata describing an ingested policy document."""

    document_id: str
    filename: str
    file_type: str
    file_size_bytes: int
    file_hash: str
    chunk_count: int
    status: str = "indexed"
    uploaded_at: str
    is_sample: bool = False


class DocumentUploadResponse(BaseModel):
    """Response returned after uploading and indexing a document."""

    message: str
    document: DocumentMetadata


class DocumentListResponse(BaseModel):
    """Response containing all indexed documents."""

    documents: List[DocumentMetadata]
    total_documents: int
    total_chunks: int


class DocumentDeleteResponse(BaseModel):
    """Response returned after deleting a document."""

    message: str
    document_id: str
    filename: str
    remaining_documents: int
    remaining_chunks: int


class ChatRequest(BaseModel):
    """Customer question payload."""

    question: str = Field(..., min_length=1, max_length=1500)


class SourceReference(BaseModel):
    """Citation metadata for a retrieved policy chunk."""

    document_id: str
    document_name: str
    page_number: Optional[int] = None
    section: Optional[str] = None
    retrieval_score: float = Field(
        ...,
        description=(
            "Cosine similarity retrieval score (0.0 to 1.0), representing semantic "
            "retrieval closeness rather than factual certainty."
        ),
    )
    excerpt: str


class ChatResponse(BaseModel):
    """Structured chatbot answer with grounded citations."""

    answer: str
    found: bool
    sources: List[SourceReference] = Field(default_factory=list)
    retrieval_score: Optional[float] = None
    score_label: str = (
        "Retrieval similarity score (measures semantic closeness to policy text, "
        "not factual certainty)"
    )
    provider_used: str
    response_time_ms: float


class HealthResponse(BaseModel):
    """Health and RAG subsystem readiness payload."""

    status: str
    embedding_model: str
    embedding_model_loaded: bool
    vector_store_ready: bool
    indexed_documents: int
    indexed_chunks: int
    similarity_threshold: float
    llm_provider: str
