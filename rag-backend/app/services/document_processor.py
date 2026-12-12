"""Document validation, text extraction, cleaning, and chunking."""

from __future__ import annotations

import hashlib
import io
import logging
import re
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

from docx import Document as DocxDocument
from pypdf import PdfReader

from app.utils.config import settings

logger = logging.getLogger("shopeasy.rag.document_processor")


class DocumentValidationError(ValueError):
    """Raised when an uploaded document fails format, size, or content checks."""


@dataclass
class ExtractedSegment:
    """Extracted text segment along with its page and section metadata."""

    text: str
    page_number: Optional[int]
    section: str


@dataclass
class TextChunk:
    """Chunked policy segment ready for embedding and FAISS indexing."""

    chunk_id: str
    document_id: str
    filename: str
    page_number: Optional[int]
    section: str
    chunk_index: int
    text: str


_HEADING_PATTERN = re.compile(
    r"^(?:#{1,4}\s+.+|\d+(?:\.\d+)*\.?\s+[A-Z][^\n]{2,90}|[A-Z][A-Z0-9\s,&/-]{4,60})$"
)


def compute_file_hash(content: bytes) -> str:
    """Return SHA-256 hex digest of raw document bytes."""
    return hashlib.sha256(content).hexdigest()


def clean_text(raw_text: str) -> str:
    """Normalize line endings, strip control characters, and collapse excess whitespace."""
    if not raw_text:
        return ""
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    # Keep printable ASCII/Unicode and newlines/tabs; strip binary control chars
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    cleaned_lines: List[str] = []
    blank_streak = 0
    for line in lines:
        if not line:
            blank_streak += 1
            if blank_streak <= 1:
                cleaned_lines.append("")
        else:
            blank_streak = 0
            cleaned_lines.append(line)
    return "\n".join(cleaned_lines).strip()


def _reflow_pdf_lines(text: str) -> str:
    """Join wrapped PDF lines within paragraphs while preserving headings and bullet items."""
    lines = text.splitlines()
    paragraphs: List[str] = []
    current = ""
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current:
                paragraphs.append(current)
                current = ""
            continue
        is_bullet_or_heading = (
            stripped.startswith(("-", "*", "•"))
            or bool(_HEADING_PATTERN.match(stripped))
        )
        if is_bullet_or_heading:
            if current:
                paragraphs.append(current)
            current = stripped
        elif not current:
            current = stripped
        elif current.endswith((".", "!", "?", ":")) and (
            stripped[0].isupper() or stripped[0].isdigit()
        ):
            paragraphs.append(current)
            current = stripped
        else:
            current = f"{current} {stripped}"
    if current:
        paragraphs.append(current)
    return "\n\n".join(paragraphs)


def _detect_section(text_block: str, fallback: str) -> str:
    """Extract the most likely heading line from a block of text."""
    for line in text_block.splitlines():
        candidate = line.strip().lstrip("#").strip()
        if candidate and _HEADING_PATTERN.match(line.strip()):
            return candidate[:120]
    return fallback


def validate_file(filename: str, content: bytes) -> Tuple[str, str]:
    """Validate filename extension, non-empty payload, and max size."""
    safe_name = Path(filename or "").name.strip()
    if not safe_name:
        raise DocumentValidationError("Filename cannot be empty.")

    ext = Path(safe_name).suffix.lower()
    if ext not in settings.allowed_extensions:
        allowed = ", ".join(sorted(settings.allowed_extensions))
        raise DocumentValidationError(
            f"Unsupported file type '{ext}'. Allowed types: {allowed}."
        )

    if not content or len(content) == 0:
        raise DocumentValidationError("Uploaded file is empty.")

    if len(content) > settings.max_file_size_bytes:
        raise DocumentValidationError(
            f"File exceeds maximum allowed size of {settings.max_file_size_mb} MB."
        )

    return safe_name, ext


def _extract_pdf(content: bytes) -> List[ExtractedSegment]:
    """Extract cleaned text page by page from PDF bytes."""
    try:
        reader = PdfReader(io.BytesIO(content))
    except Exception as exc:
        raise DocumentValidationError(f"Unreadable or corrupted PDF file: {exc}") from exc

    if reader.is_encrypted:
        raise DocumentValidationError(
            "Encrypted PDF files are not supported. Please upload an unencrypted PDF."
        )

    segments: List[ExtractedSegment] = []
    current_section = "General Policy"
    for page_idx, page in enumerate(reader.pages, start=1):
        try:
            raw = page.extract_text() or ""
        except Exception as exc:
            logger.warning("Failed extracting PDF page %d: %s", page_idx, exc)
            continue
        cleaned = _reflow_pdf_lines(clean_text(raw))
        if not cleaned:
            continue
        current_section = _detect_section(cleaned, current_section)
        segments.append(
            ExtractedSegment(
                text=cleaned,
                page_number=page_idx,
                section=current_section,
            )
        )
    return segments


def _extract_docx(content: bytes) -> List[ExtractedSegment]:
    """Extract paragraphs and tables grouped by headings from DOCX bytes."""
    try:
        doc = DocxDocument(io.BytesIO(content))
    except Exception as exc:
        raise DocumentValidationError(f"Unreadable or corrupted DOCX file: {exc}") from exc

    segments: List[ExtractedSegment] = []
    current_section = "General Policy"
    buffer: List[str] = []
    section_index = 1

    def flush_buffer() -> None:
        nonlocal section_index
        text = clean_text("\n".join(buffer))
        if text:
            segments.append(
                ExtractedSegment(
                    text=text,
                    page_number=section_index,
                    section=current_section,
                )
            )
            section_index += 1
        buffer.clear()

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        style_name = (para.style.name or "").lower() if para.style else ""
        is_heading = style_name.startswith("heading") or bool(
            _HEADING_PATTERN.match(text)
        )
        if is_heading and buffer:
            flush_buffer()
            current_section = text.lstrip("#").strip()[:120]
        elif is_heading and not buffer:
            current_section = text.lstrip("#").strip()[:120]
        buffer.append(text)

    for table in doc.tables:
        rows_text: List[str] = []
        for row in table.rows:
            cells = [c.text.strip().replace("\n", " ") for c in row.cells]
            if any(cells):
                rows_text.append(" | ".join(cells))
        if rows_text:
            buffer.append("\n".join(rows_text))

    flush_buffer()
    return segments


def _extract_txt(content: bytes) -> List[ExtractedSegment]:
    """Extract text from UTF-8 or Latin-1 encoded TXT files split by sections."""
    decoded: Optional[str] = None
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            decoded = content.decode(encoding)
            break
        except UnicodeDecodeError:
            continue

    if decoded is None:
        raise DocumentValidationError("Unable to decode text file with supported encodings.")

    cleaned = clean_text(decoded)
    if not cleaned:
        return []

    segments: List[ExtractedSegment] = []
    current_section = "General Policy"
    buffer: List[str] = []
    section_index = 1

    for line in cleaned.splitlines():
        stripped = line.strip()
        if stripped and _HEADING_PATTERN.match(stripped) and buffer:
            block = clean_text("\n".join(buffer))
            if block:
                segments.append(
                    ExtractedSegment(
                        text=block,
                        page_number=section_index,
                        section=current_section,
                    )
                )
                section_index += 1
            buffer = [stripped]
            current_section = stripped.lstrip("#").strip()[:120]
        else:
            if stripped and _HEADING_PATTERN.match(stripped) and not buffer:
                current_section = stripped.lstrip("#").strip()[:120]
            buffer.append(line)

    tail = clean_text("\n".join(buffer))
    if tail:
        segments.append(
            ExtractedSegment(
                text=tail,
                page_number=section_index,
                section=current_section,
            )
        )
    return segments


def extract_segments(filename: str, content: bytes) -> List[ExtractedSegment]:
    """Extract structured text segments from PDF, DOCX, or TXT bytes."""
    _, ext = validate_file(filename, content)
    if ext == ".pdf":
        segments = _extract_pdf(content)
    elif ext == ".docx":
        segments = _extract_docx(content)
    elif ext == ".txt":
        segments = _extract_txt(content)
    else:
        raise DocumentValidationError(f"Unsupported extension: {ext}")

    if not segments or not any(seg.text.strip() for seg in segments):
        raise DocumentValidationError(
            "No readable text could be extracted from the uploaded document."
        )
    return segments


def _split_long_paragraph(paragraph: str, chunk_size: int, overlap: int) -> List[str]:
    """Split a paragraph larger than chunk_size along sentence boundaries."""
    sentences = re.split(r"(?<=[.!?])\s+", paragraph.strip())
    chunks: List[str] = []
    current = ""
    for sentence in sentences:
        if len(sentence) > chunk_size:
            if current:
                chunks.append(current.strip())
                current = ""
            step = max(1, chunk_size - overlap)
            for idx in range(0, len(sentence), step):
                part = sentence[idx : idx + chunk_size].strip()
                if part:
                    chunks.append(part)
            continue

        candidate = f"{current} {sentence}".strip() if current else sentence
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current:
                chunks.append(current.strip())
                tail = current[-overlap:].strip() if overlap > 0 else ""
                current = f"{tail} {sentence}".strip() if tail else sentence
            else:
                current = sentence
    if current:
        chunks.append(current.strip())
    return chunks


def chunk_segments(
    document_id: str,
    filename: str,
    segments: List[ExtractedSegment],
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
) -> List[TextChunk]:
    """Split extracted document segments into overlapping chunks with metadata."""
    size = chunk_size or settings.chunk_size
    overlap = chunk_overlap if chunk_overlap is not None else settings.chunk_overlap
    chunks: List[TextChunk] = []
    chunk_counter = 0

    for segment in segments:
        paragraphs = [p.strip() for p in segment.text.split("\n\n") if p.strip()]
        if not paragraphs:
            paragraphs = [segment.text.strip()]

        current = ""
        for para in paragraphs:
            if len(para) > size:
                if current:
                    chunks.append(
                        TextChunk(
                            chunk_id=str(uuid.uuid4()),
                            document_id=document_id,
                            filename=filename,
                            page_number=segment.page_number,
                            section=segment.section,
                            chunk_index=chunk_counter,
                            text=current.strip(),
                        )
                    )
                    chunk_counter += 1
                    current = ""
                for sub in _split_long_paragraph(para, size, overlap):
                    chunks.append(
                        TextChunk(
                            chunk_id=str(uuid.uuid4()),
                            document_id=document_id,
                            filename=filename,
                            page_number=segment.page_number,
                            section=segment.section,
                            chunk_index=chunk_counter,
                            text=sub,
                        )
                    )
                    chunk_counter += 1
                continue

            candidate = f"{current}\n\n{para}".strip() if current else para
            if len(candidate) <= size:
                current = candidate
            else:
                if current:
                    chunks.append(
                        TextChunk(
                            chunk_id=str(uuid.uuid4()),
                            document_id=document_id,
                            filename=filename,
                            page_number=segment.page_number,
                            section=segment.section,
                            chunk_index=chunk_counter,
                            text=current.strip(),
                        )
                    )
                    chunk_counter += 1
                    tail = current[-overlap:].strip() if overlap > 0 else ""
                    current = f"{tail}\n\n{para}".strip() if tail else para
                else:
                    current = para

        if current:
            chunks.append(
                TextChunk(
                    chunk_id=str(uuid.uuid4()),
                    document_id=document_id,
                    filename=filename,
                    page_number=segment.page_number,
                    section=segment.section,
                    chunk_index=chunk_counter,
                    text=current.strip(),
                )
            )
            chunk_counter += 1

    return chunks
