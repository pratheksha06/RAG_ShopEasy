"""Application configuration loaded from environment variables."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


class Settings:
    """Centralized configuration for the ShopEasy RAG service."""

    def __init__(self) -> None:
        self.host: str = os.getenv("HOST", "0.0.0.0")
        self.port: int = int(os.getenv("PORT", "8000"))
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()

        self.base_dir: Path = BASE_DIR
        self.data_dir: Path = BASE_DIR / "data"
        self.policies_dir: Path = Path(
            os.getenv("POLICIES_DIR", str(self.data_dir / "policies"))
        )
        self.faiss_index_dir: Path = Path(
            os.getenv("FAISS_INDEX_DIR", str(self.data_dir / "faiss_index"))
        )

        self.embedding_model_name: str = os.getenv(
            "EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2"
        )
        self.similarity_threshold: float = float(
            os.getenv("SIMILARITY_THRESHOLD", "0.38")
        )
        self.top_k_results: int = int(os.getenv("TOP_K_RESULTS", "5"))
        self.chunk_size: int = int(os.getenv("CHUNK_SIZE", "650"))
        self.chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "120"))
        self.max_file_size_mb: int = int(os.getenv("MAX_FILE_SIZE_MB", "10"))
        self.max_file_size_bytes: int = self.max_file_size_mb * 1024 * 1024
        self.allowed_extensions = {".pdf", ".docx", ".txt"}

        self.auto_ingest_sample_policies: bool = (
            os.getenv("AUTO_INGEST_SAMPLE_POLICIES", "true").lower() == "true"
        )

        self.llm_provider: str = os.getenv("LLM_PROVIDER", "auto").lower()
        self.llm_temperature: float = float(os.getenv("LLM_TEMPERATURE", "0.0"))
        self.llm_max_tokens: int = int(os.getenv("LLM_MAX_TOKENS", "512"))
        self.llm_timeout_seconds: float = float(
            os.getenv("LLM_TIMEOUT_SECONDS", "30")
        )

        self.openai_api_key: str = os.getenv("OPENAI_API_KEY", "").strip()
        self.openai_base_url: str = os.getenv(
            "OPENAI_BASE_URL", "https://api.openai.com/v1"
        ).rstrip("/")
        self.openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

        self.gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
        self.gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

        self.ollama_base_url: str = os.getenv(
            "OLLAMA_BASE_URL", "http://localhost:11434"
        ).rstrip("/")
        self.ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3.2")

        raw_origins = os.getenv(
            "CORS_ORIGINS", "http://localhost:3000,http://localhost:8080"
        )
        self.cors_origins: List[str] = [
            o.strip() for o in raw_origins.split(",") if o.strip()
        ]

        self.policies_dir.mkdir(parents=True, exist_ok=True)
        self.faiss_index_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()


def configure_logging() -> logging.Logger:
    """Configure root logger for structured service output."""
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    return logging.getLogger("shopeasy.rag")
