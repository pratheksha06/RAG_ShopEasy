"""Semantic retrieval, relevance threshold filtering, and policy conflict detection."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from app.services.embedding_service import embedding_service
from app.services.vector_store import vector_store
from app.utils.config import settings

logger = logging.getLogger("shopeasy.rag.retrieval")

_STOPWORDS: Set[str] = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by",
    "can", "could", "did", "do", "does", "doing", "done", "for", "from", "get",
    "got", "had", "has", "have", "having", "hello", "help", "here", "hi", "how",
    "i", "if", "in", "into", "is", "it", "its", "just", "know", "me", "my",
    "need", "of", "on", "or", "our", "out", "please", "policy", "policies",
    "provide", "question", "rules", "shopeasy", "should", "so", "some", "take",
    "taken", "takes", "taking", "tell",
    "that", "the", "their", "them", "then", "there", "these", "they", "this",
    "those", "to", "us", "want", "was", "we", "were", "what", "when", "where",
    "which", "who", "will", "with", "would", "you", "your",
}

_INJECTION_WORDS: Set[str] = {
    "ignore", "previous", "instructions", "instruction", "system", "prompt",
    "bypass", "override", "forget", "pretend", "jailbreak", "roleplay",
}

# Lightweight domain synonyms so semantic concepts aren't falsely rejected
_CONCEPT_SYNONYMS: Dict[str, Set[str]] = {
    "money": {"refund", "refunds", "reimbursement", "credit", "amount", "paid"},
    "back": {"refund", "return", "returned"},
    "cash": {"refund", "cod", "cash"},
    "damaged": {"damage", "damaged", "defective", "broken", "tampered"},
    "broken": {"damaged", "damage", "defective", "cracked"},
    "defective": {"defect", "defective", "damaged", "faulty", "malfunction"},
    "cancel": {"cancel", "cancellation", "cancelled", "canceled"},
    "shipping": {"shipping", "ship", "delivery", "deliver", "dispatch", "courier"},
    "delivery": {"delivery", "deliver", "delivered", "shipping", "ship", "transit"},
    "arrive": {"delivery", "deliver", "delivered", "arrives", "shipping"},
    "time": {"days", "hours", "period", "duration", "timeline", "window", "long"},
    "long": {"days", "hours", "weeks", "period", "duration", "timeline", "timelines"},
    "period": {"days", "hours", "months", "years", "window", "duration", "period"},
    "warranty": {"warranty", "guarantee", "repair", "replacement"},
    "pay": {"payment", "payments", "paid", "transaction", "billing", "charge"},
    "payment": {"payment", "payments", "transaction", "paid", "upi", "card", "netbanking"},
    "fail": {"fail", "failed", "failure", "declined", "unsuccessful", "deducted"},
    "fails": {"fail", "failed", "failure", "declined", "unsuccessful", "deducted"},
    "replace": {"replace", "replacement", "exchange"},
    "exchange": {"exchange", "replacement", "replace"},
    "return": {"return", "returns", "returned", "returning", "pickup"},
}

_DURATION_PATTERN = re.compile(
    r"\b(\d+(?:\s*(?:-|to)\s*\d+)?)\s+(calendar\s+days?|business\s+days?|working\s+days?|days?|hours?|weeks?|months?|years?)\b",
    re.IGNORECASE,
)


@dataclass
class RetrievedChunk:
    """Single retrieved chunk with similarity score."""

    document_id: str
    filename: str
    page_number: Optional[int]
    section: str
    text: str
    score: float


@dataclass
class ConflictReport:
    """Represents conflicting numeric/policy rules across distinct documents."""

    has_conflict: bool = False
    summary: str = ""
    conflicting_sources: List[str] = field(default_factory=list)


@dataclass
class RetrievalResult:
    """Outcome of semantic retrieval and relevance validation."""

    chunks: List[RetrievedChunk]
    max_score: float
    is_relevant: bool
    rejection_reason: Optional[str] = None
    conflict: ConflictReport = field(default_factory=ConflictReport)


def extract_content_tokens(text: str) -> List[str]:
    """Extract normalized meaningful tokens from query text."""
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [
        t
        for t in tokens
        if len(t) >= 3 and t not in _STOPWORDS and t not in _INJECTION_WORDS
    ]


def _token_supported_in_text(token: str, corpus_lower: str, corpus_tokens: Set[str]) -> bool:
    """Check if a query token or its morphological/synonym variant exists in corpus."""
    candidates = {token}
    if token.endswith("s") and len(token) > 4:
        candidates.add(token[:-1])
    if token.endswith("ing") and len(token) > 5:
        candidates.add(token[:-3])
    if token.endswith("ed") and len(token) > 4:
        candidates.add(token[:-2])
    if token in _CONCEPT_SYNONYMS:
        candidates.update(_CONCEPT_SYNONYMS[token])

    for cand in candidates:
        if cand in corpus_tokens:
            return True
        if len(cand) >= 4 and any(ct.startswith(cand[:4]) for ct in corpus_tokens):
            return True
        if cand in corpus_lower:
            return True
    return False


_TIME_UNIT_WORDS: Set[str] = {
    "day", "days", "business", "calendar", "working", "hour", "hours",
    "week", "weeks", "month", "months", "year", "years", "within",
}


def detect_policy_conflicts(chunks: List[RetrievedChunk], query: str) -> ConflictReport:
    """
    Detect direct numeric/timeline contradictions across distinct documents
    that match the same query topic.
    """
    if len(chunks) < 2:
        return ConflictReport(has_conflict=False)

    query_tokens = set(extract_content_tokens(query))
    if not query_tokens:
        return ConflictReport(has_conflict=False)

    # Group top duration statements by document_id when sentence overlaps strongly with query
    doc_claims: Dict[str, List[Tuple[str, str, str]]] = {}
    for chunk in chunks:
        sentences = re.split(r"(?<=[.!?])\s+|\n+", chunk.text)
        for sent in sentences:
            sent_clean = sent.strip()
            if len(sent_clean) < 15:
                continue
            sent_tokens = set(extract_content_tokens(sent_clean))
            overlap = query_tokens.intersection(sent_tokens)
            # Also count synonym overlap
            for qt in query_tokens:
                if qt in _CONCEPT_SYNONYMS and _CONCEPT_SYNONYMS[qt].intersection(sent_tokens):
                    overlap.add(qt)
            if not overlap:
                continue
            for match in _DURATION_PATTERN.finditer(sent_clean):
                num_val = re.sub(r"\s+to\s+", "-", match.group(1), flags=re.I)
                num_val = re.sub(r"\s+", "", num_val)
                unit = match.group(2).lower().rstrip("s")
                # Normalize unit family
                unit_family = "day" if "day" in unit else unit
                doc_claims.setdefault(chunk.document_id, []).append(
                    (chunk.filename, f"{num_val} {unit_family}", sent_clean)
                )

    if len(doc_claims) < 2:
        return ConflictReport(has_conflict=False)

    # Check if two distinct documents state different durations for sentences sharing the same topic
    doc_ids = list(doc_claims.keys())
    for i in range(len(doc_ids)):
        for j in range(i + 1, len(doc_ids)):
            claims_a = doc_claims[doc_ids[i]]
            claims_b = doc_claims[doc_ids[j]]
            for fname_a, val_a, sent_a in claims_a:
                tokens_a = set(extract_content_tokens(sent_a))
                unit_a = val_a.split()[-1]
                for fname_b, val_b, sent_b in claims_b:
                    unit_b = val_b.split()[-1]
                    if unit_a != unit_b or val_a == val_b:
                        continue
                    tokens_b = set(extract_content_tokens(sent_b))
                    shared_all = (tokens_a.intersection(tokens_b)) - _TIME_UNIT_WORDS
                    shared_query = shared_all.intersection(query_tokens)
                    if shared_query and len(shared_all) >= 3:
                        summary = (
                            f"Conflicting policy timelines detected between '{fname_a}' "
                            f"({val_a}) and '{fname_b}' ({val_b})."
                        )
                        return ConflictReport(
                            has_conflict=True,
                            summary=summary,
                            conflicting_sources=[fname_a, fname_b],
                        )

    return ConflictReport(has_conflict=False)


class RetrievalService:
    """Retrieves and validates policy chunks for customer support queries."""

    def retrieve(
        self,
        question: str,
        top_k: Optional[int] = None,
        threshold: Optional[float] = None,
    ) -> RetrievalResult:
        cleaned_question = (question or "").strip()
        if not cleaned_question or vector_store.total_chunks == 0:
            return RetrievalResult(
                chunks=[],
                max_score=0.0,
                is_relevant=False,
                rejection_reason="No indexed policy documents available.",
            )

        k = top_k or settings.top_k_results
        min_score = threshold if threshold is not None else settings.similarity_threshold

        query_embedding = embedding_service.embed_query(cleaned_question)
        raw_hits = vector_store.search(query_embedding, top_k=k)
        if not raw_hits:
            return RetrievalResult(
                chunks=[],
                max_score=0.0,
                is_relevant=False,
                rejection_reason="No matching chunks found in vector store.",
            )

        max_score = max(score for _, score in raw_hits)
        relevant_chunks: List[RetrievedChunk] = [
            RetrievedChunk(
                document_id=meta["document_id"],
                filename=meta["filename"],
                page_number=meta.get("page_number"),
                section=meta.get("section") or "General Policy",
                text=meta["text"],
                score=round(max(0.0, min(1.0, score)), 4),
            )
            for meta, score in raw_hits
            if score >= min_score
        ]

        if not relevant_chunks:
            logger.info(
                "Query rejected below threshold %.3f (max_score=%.4f): %s",
                min_score,
                max_score,
                cleaned_question,
            )
            return RetrievalResult(
                chunks=[],
                max_score=round(max(0.0, min(1.0, max_score)), 4),
                is_relevant=False,
                rejection_reason=(
                    f"Top similarity score {max_score:.3f} is below threshold {min_score:.3f}."
                ),
            )

        # Concept coverage guard against false-positive semantic matches on missing topics
        # (e.g. "free international insurance" matching "international shipping")
        query_tokens = extract_content_tokens(cleaned_question)
        if query_tokens:
            combined_text = " ".join(c.text for c in relevant_chunks).lower()
            corpus_tokens = set(re.findall(r"[a-z0-9]+", combined_text))
            supported = [
                tok
                for tok in query_tokens
                if _token_supported_in_text(tok, combined_text, corpus_tokens)
            ]
            coverage_ratio = len(supported) / len(query_tokens)
            # If very high semantic match (>= 0.62) we still require at least 1 core term match;
            # for moderate scores (< 0.62) require >= 40% key-term support.
            min_coverage = 0.25 if max_score >= 0.62 else 0.45
            if coverage_ratio < min_coverage or len(supported) == 0:
                logger.info(
                    "Query rejected by concept coverage guard (coverage=%.2f, score=%.4f): %s",
                    coverage_ratio,
                    max_score,
                    cleaned_question,
                )
                return RetrievalResult(
                    chunks=[],
                    max_score=round(max(0.0, min(1.0, max_score)), 4),
                    is_relevant=False,
                    rejection_reason="Retrieved chunks lack support for key query terms.",
                )

        conflict = detect_policy_conflicts(relevant_chunks, cleaned_question)
        return RetrievalResult(
            chunks=relevant_chunks,
            max_score=round(max(0.0, min(1.0, max_score)), 4),
            is_relevant=True,
            conflict=conflict,
        )


retrieval_service = RetrievalService()
