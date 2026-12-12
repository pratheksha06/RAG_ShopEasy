"""Customer support chat endpoint implementing strict RAG grounding."""

from __future__ import annotations

import logging
import time
from typing import List

from fastapi import APIRouter, HTTPException, status

from app.models.schemas import ChatRequest, ChatResponse, SourceReference
from app.services.llm_service import NOT_FOUND_MESSAGE, llm_service
from app.services.retrieval_service import retrieval_service

logger = logging.getLogger("shopeasy.rag.routes.chat")

router = APIRouter(prefix="/api", tags=["Chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat_with_policies(payload: ChatRequest) -> ChatResponse:
    """Answer customer questions exclusively from retrieved ShopEasy policy documents."""
    question = payload.question.strip()
    if not question:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question cannot be empty.",
        )

    start_time = time.perf_counter()
    retrieval = retrieval_service.retrieve(question)
    answer, found, provider_used = llm_service.generate_answer(question, retrieval)
    elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)

    if not found or answer.strip() == NOT_FOUND_MESSAGE:
        return ChatResponse(
            answer=NOT_FOUND_MESSAGE,
            found=False,
            sources=[],
            retrieval_score=retrieval.max_score if retrieval.max_score > 0 else None,
            provider_used=provider_used,
            response_time_ms=elapsed_ms,
        )

    sources: List[SourceReference] = []
    seen_keys = set()
    for chunk in retrieval.chunks:
        key = (chunk.document_id, chunk.page_number, chunk.section)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        excerpt = chunk.text[:320].strip()
        if len(chunk.text) > 320:
            excerpt += "..."
        sources.append(
            SourceReference(
                document_id=chunk.document_id,
                document_name=chunk.filename,
                page_number=chunk.page_number,
                section=chunk.section,
                retrieval_score=chunk.score,
                excerpt=excerpt,
            )
        )

    return ChatResponse(
        answer=answer,
        found=True,
        sources=sources[:3],
        retrieval_score=retrieval.max_score,
        provider_used=provider_used,
        response_time_ms=elapsed_ms,
    )
