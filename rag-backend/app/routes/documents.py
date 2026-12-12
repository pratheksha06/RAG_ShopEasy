"""Document management REST API endpoints."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.models.schemas import (
    DocumentDeleteResponse,
    DocumentListResponse,
    DocumentMetadata,
    DocumentUploadResponse,
)
from app.services.document_processor import (
    DocumentValidationError,
    chunk_segments,
    compute_file_hash,
    extract_segments,
    validate_file,
)
from app.services.embedding_service import embedding_service
from app.services.vector_store import DuplicateDocumentError, vector_store
from app.utils.config import settings

logger = logging.getLogger("shopeasy.rag.routes.documents")

router = APIRouter(prefix="/api/documents", tags=["Documents"])


def ingest_document_bytes(
    filename: str,
    content: bytes,
    is_sample: bool = False,
    persist_raw_file: bool = True,
) -> DocumentMetadata:
    """Validate, extract, chunk, embed, and store a policy document in FAISS."""
    safe_name, ext = validate_file(filename, content)
    file_hash = compute_file_hash(content)
    vector_store.check_duplicate(safe_name, file_hash)

    segments = extract_segments(safe_name, content)
    document_id = str(uuid.uuid4())
    chunks = chunk_segments(document_id=document_id, filename=safe_name, segments=segments)
    if not chunks:
        raise DocumentValidationError("Document did not produce any indexable text chunks.")

    embeddings = embedding_service.embed_texts([chunk.text for chunk in chunks])

    if persist_raw_file:
        target_path = settings.policies_dir / f"{document_id}_{safe_name}"
        target_path.write_bytes(content)

    doc_meta = DocumentMetadata(
        document_id=document_id,
        filename=safe_name,
        file_type=ext.lstrip("."),
        file_size_bytes=len(content),
        file_hash=file_hash,
        chunk_count=len(chunks),
        status="indexed",
        uploaded_at=datetime.now(timezone.utc).isoformat(),
        is_sample=is_sample,
    )
    return vector_store.add_document(doc_meta, chunks, embeddings)


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(file: UploadFile = File(...)) -> DocumentUploadResponse:
    """Upload a PDF, DOCX, or TXT policy document and index it into FAISS."""
    try:
        content = await file.read()
        doc_meta = ingest_document_bytes(
            filename=file.filename or "",
            content=content,
            is_sample=False,
            persist_raw_file=True,
        )
        return DocumentUploadResponse(
            message=f"Document '{doc_meta.filename}' uploaded and indexed successfully.",
            document=doc_meta,
        )
    except DuplicateDocumentError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except DocumentValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected error during document upload: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process document: {exc}",
        ) from exc


@router.get("", response_model=DocumentListResponse)
async def list_documents() -> DocumentListResponse:
    """List all uploaded and indexed policy documents."""
    docs = vector_store.list_documents()
    return DocumentListResponse(
        documents=docs,
        total_documents=len(docs),
        total_chunks=vector_store.total_chunks,
    )


@router.delete("/{document_id}", response_model=DocumentDeleteResponse)
async def delete_document(document_id: str) -> DocumentDeleteResponse:
    """Delete a policy document and rebuild FAISS so its chunks are no longer retrievable."""
    removed = vector_store.delete_document(document_id)
    if removed is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document with ID '{document_id}' not found.",
        )

    # Remove persisted raw upload file if present
    for saved_file in Path(settings.policies_dir).glob(f"{document_id}_*"):
        try:
            saved_file.unlink(missing_ok=True)
        except OSError as exc:
            logger.warning("Could not remove raw policy file %s: %s", saved_file, exc)

    return DocumentDeleteResponse(
        message=f"Document '{removed.filename}' removed from knowledge base.",
        document_id=document_id,
        filename=removed.filename,
        remaining_documents=vector_store.total_documents,
        remaining_chunks=vector_store.total_chunks,
    )
