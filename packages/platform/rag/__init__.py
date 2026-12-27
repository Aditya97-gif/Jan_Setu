"""
Jan Setu · RAG (Retrieval Augmented Generation)
──────────────────────────────────────────────────
Clause-aware chunker, mock retriever, citation verifier.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class Chunk:
    text: str
    doc_id: str = "default"
    chunk_id: str = ""
    page: int = 0
    clause_ref: str = ""
    chunk_index: int = 0
    char_start: int = 0
    char_end: int = 0
    source_type: str = "policy_doc"
    url: Optional[str] = None
    score: float = 1.0

    def __post_init__(self):
        if not self.chunk_id:
            self.chunk_id = hashlib.md5(self.text.encode()).hexdigest()[:12]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "doc_id": self.doc_id,
            "text": self.text,
            "page": self.page,
            "clause_ref": self.clause_ref,
            "chunk_index": self.chunk_index,
            "char_span": [self.char_start, self.char_end],
            "source_type": self.source_type,
            "url": self.url,
            "score": self.score,
        }


# ── Clause-aware chunker ──────────────────────────────────────────────

def clause_aware_chunker(
    text: str,
    doc_id: str = "default",
    chunk_size: int = 800,
) -> List[Chunk]:
    """
    Split document text into citation-preserving chunks.
    Detects Section/Rule/Clause boundaries and numbered lists.
    """
    pattern = re.compile(
        r"(?=\b(?:Section|Rule|Clause|Article|Schedule|Annexure)\s+\d+|^\d+[\.\)]\s)",
        re.IGNORECASE | re.MULTILINE,
    )
    raw_parts = pattern.split(text)
    chunks: List[Chunk] = []
    char_pos = 0
    idx = 0

    for part in raw_parts:
        part = part.strip()
        if not part:
            continue
        clause_match = re.match(
            r"((?:Section|Rule|Clause|Article|Schedule|Annexure)\s+[\d.]+|\d+[\.\)])",
            part,
            re.IGNORECASE,
        )
        clause_ref = clause_match.group(0) if clause_match else ""

        while part:
            chunk_text = part[:chunk_size]
            part = part[chunk_size:]
            chunks.append(Chunk(
                text=chunk_text,
                doc_id=doc_id,
                clause_ref=clause_ref,
                chunk_index=idx,
                char_start=char_pos,
                char_end=char_pos + len(chunk_text),
            ))
            char_pos += len(chunk_text)
            idx += 1

    return chunks


# Alias expected by older callers
def clause_aware_chunk(text: str, max_chars: int = 1500, doc_id: str = "default") -> List[Chunk]:
    return clause_aware_chunker(text, doc_id=doc_id, chunk_size=max_chars)


# ── Citation verification ─────────────────────────────────────────────

def verify_citation(citation: Dict[str, Any], source_text: str) -> bool:
    """
    Verify that a cited quote_span (or text) actually appears in the source text.
    """
    quote = citation.get("quote_span") or citation.get("text") or ""
    if not quote or not source_text:
        return False
    needle = quote[:40].strip()
    return needle.lower() in source_text.lower()


class CitationVerifier:
    """
    Verifies that claims in LLM output are supported by source text.
    Flags unverified claims rather than removing them.
    """

    def verify_and_flag(
        self,
        result: Dict[str, Any],
        source_text: str,
        threshold: float = 0.25,
    ) -> Dict[str, Any]:
        if not isinstance(result, dict):
            return result

        result = dict(result)
        text_to_check = (
            result.get("answer", "")
            or result.get("summary_plain", "")
            or result.get("reasoning", "")
            or ""
        )

        if not text_to_check or not source_text:
            result.setdefault("unverified_claims", False)
            return result

        claim_words = set(text_to_check.lower().split())
        source_words = set(source_text.lower().split())
        overlap = len(claim_words & source_words) / max(len(claim_words), 1)

        result["unverified_claims"] = overlap < threshold
        if result["unverified_claims"] and "citations" not in result:
            result["citations"] = []

        return result


# ── Mock Retriever ────────────────────────────────────────────────────

_MOCK_CHUNKS: List[Dict[str, Any]] = [
    {
        "chunk_id": "mock-001",
        "doc_id": "seed-001",
        "text": "Annual family income must not exceed ₹8,00,000 for eligibility under this scheme. [Section 2.2]",
        "page": 2,
        "clause_ref": "Section 2.2",
        "chunk_index": 0,
        "source_type": "policy_doc",
        "score": 0.92,
    },
    {
        "chunk_id": "mock-002",
        "doc_id": "seed-001",
        "text": "The scholarship amount is up to ₹50,000 per annum, paid directly via DBT. [Section 3.1]",
        "page": 3,
        "clause_ref": "Section 3.1",
        "chunk_index": 1,
        "source_type": "policy_doc",
        "score": 0.87,
    },
    {
        "chunk_id": "mock-003",
        "doc_id": "seed-001",
        "text": "Applicants must belong to SC, ST, OBC, or EWS category and be below 25 years of age. [Section 2.1, 2.4]",
        "page": 1,
        "clause_ref": "Section 2.1",
        "chunk_index": 2,
        "source_type": "policy_doc",
        "score": 0.84,
    },
    {
        "chunk_id": "mock-004",
        "doc_id": "seed-001",
        "text": "Required documents: Aadhaar card, income certificate from competent authority, caste certificate, marksheet of last examination passed, and bank passbook first page. [Section 4.2]",
        "page": 4,
        "clause_ref": "Section 4.2",
        "chunk_index": 3,
        "source_type": "policy_doc",
        "score": 0.78,
    },
    {
        "chunk_id": "mock-ts-001",
        "doc_id": "truthshield-seed",
        "text": "The PM Garib Kalyan Anna Yojana provides 5kg free foodgrain per person per month to beneficiaries. Source: PIB press release dated 1 Jan 2024.",
        "page": 1,
        "clause_ref": "Section 1",
        "chunk_index": 0,
        "source_type": "official",
        "score": 0.81,
        "url": "https://pib.gov.in/mock",
    },
]


class RAGRetriever:
    """Base class for retrieval."""
    def retrieve(self, query: str, namespace: str = "default", top_k: int = 4) -> List[Dict[str, Any]]:
        raise NotImplementedError

    def retrieve_from_list(self, query: str, chunks: List[Dict[str, Any]], top_k: int = 4) -> List[Dict[str, Any]]:
        raise NotImplementedError


class MockRetriever(RAGRetriever):
    """In-memory retriever with deterministic mock corpus fallback."""

    def __init__(self) -> None:
        self._chunks: List[Chunk] = []

    def index(self, chunks: List[Chunk]) -> None:
        self._chunks.extend(chunks)

    def retrieve(
        self,
        query: str,
        namespace: str = "default",
        top_k: int = 4,
    ) -> List[Dict[str, Any]]:
        if self._chunks:
            pool = [c.to_dict() for c in self._chunks]
            return self.retrieve_from_list(query, pool, top_k=top_k)
        return _MOCK_CHUNKS[:top_k]

    def retrieve_from_list(
        self,
        query: str,
        chunks: List[Dict[str, Any]],
        top_k: int = 4,
    ) -> List[Dict[str, Any]]:
        query_words = set(query.lower().split())
        scored = []
        for c in chunks:
            text_words = set(c.get("text", "").lower().split())
            overlap = len(query_words & text_words)
            scored.append({**c, "score": max(0.35, overlap / max(len(query_words), 1))})
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k] if scored else _MOCK_CHUNKS[:top_k]
