"""FastAPI entrypoint for ShopEasy RAG Customer Support Backend."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.models.schemas import HealthResponse
from app.routes.chat import router as chat_router
from app.routes.documents import router as documents_router
from app.services.embedding_service import embedding_service
from app.services.llm_service import llm_service
from app.services.sample_policies import ensure_sample_policies_loaded
from app.services.vector_store import vector_store
from app.utils.config import configure_logging, settings

logger = configure_logging()


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Load embedding model and bootstrap demonstration policy index on startup."""
    logger.info("Starting ShopEasy RAG service...")
    embedding_service.warmup()
    ensure_sample_policies_loaded()
    logger.info(
        "ShopEasy RAG ready: %d documents, %d chunks indexed.",
        vector_store.total_documents,
        vector_store.total_chunks,
    )
    yield
    logger.info("Shutting down ShopEasy RAG service.")


app = FastAPI(
    title="ShopEasy RAG Customer Support API",
    description=(
        "Retrieval-Augmented Generation API for ShopEasy customer support using "
        "FAISS, sentence-transformers/all-MiniLM-L6-v2, and strict grounded validation."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents_router)
app.include_router(chat_router)


@app.get("/api/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    """Report backend, embedding model, and FAISS index health."""
    return HealthResponse(
        status="ok",
        embedding_model=settings.embedding_model_name,
        embedding_model_loaded=embedding_service.is_loaded,
        vector_store_ready=vector_store.index is not None,
        indexed_documents=vector_store.total_documents,
        indexed_chunks=vector_store.total_chunks,
        similarity_threshold=settings.similarity_threshold,
        llm_provider=llm_service.active_provider_name(),
    )
