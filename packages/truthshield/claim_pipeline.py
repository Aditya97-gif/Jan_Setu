"""
Jan Setu · TruthShield — Claim Pipeline
─────────────────────────────────────────
Real-time claim verification: extract → evidence retrieval → verdict generation.

SAFETY rules:
- Never output a hard "FALSE" label — always a confidence bucket
- Must abstain if no evidence found
- Every verdict must cite sources
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from packages.platform.llm.gateway import LLMGateway, LLMResponse
    from packages.platform.rag import MockRetriever
except ImportError:
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))
    from packages.platform.llm.gateway import LLMGateway, LLMResponse
    from packages.platform.rag import MockRetriever


_llm: Optional[LLMGateway] = None
_retriever: Optional[MockRetriever] = None


def _get_llm() -> LLMGateway:
    global _llm
    if _llm is None:
        _llm = LLMGateway()
    return _llm


def _get_retriever() -> MockRetriever:
    global _retriever
    if _retriever is None:
        _retriever = MockRetriever()
    return _retriever


# ── Claim data classes ────────────────────────────────────────────────

VERDICT_BUCKETS = {
    "supported":           (0.75, 1.01),
    "likely_true":         (0.55, 0.75),
    "unverifiable":        (0.40, 0.55),
    "likely_false":        (0.20, 0.40),
    "contradicted":        (0.00, 0.20),
}


@dataclass
class ExtractedClaim:
    claim_id: str
    text: str
    entities: List[str]
    claim_type: str    # "statistical" | "event" | "quote" | "policy" | "other"
    language: str = "en"
    source_text: str = ""
    checksum: str = ""


@dataclass
class Evidence:
    source_id: str
    source_type: str   # "policy_doc" | "news" | "official" | "seed"
    excerpt: str
    relevance: float
    url: Optional[str] = None


@dataclass
class Verdict:
    claim_id: str
    label: str              # one of VERDICT_BUCKETS keys
    confidence: float       # 0.0 – 1.0
    reasoning: str
    evidence: List[Evidence]
    limitations: List[str]
    priority_score: float   # 0.0 – 1.0 (urgency × harm)
    abstained: bool = False
    generated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "claim_id": self.claim_id,
            "label": self.label,
            "confidence": round(self.confidence, 4),
            "reasoning": self.reasoning,
            "evidence": [
                {
                    "source_id": e.source_id,
                    "source_type": e.source_type,
                    "excerpt": e.excerpt[:300],
                    "relevance": round(e.relevance, 4),
                    "url": e.url,
                }
                for e in self.evidence
            ],
            "limitations": self.limitations,
            "priority_score": round(self.priority_score, 4),
            "abstained": self.abstained,
            "generated_at": self.generated_at,
        }


STANDARD_LIMITATIONS = [
    "Verification is based on available indexed sources only",
    "Real-time information may not be available",
    "Context may alter interpretation significantly",
    "Human expert review recommended for high-stakes decisions",
]


# ── Language detection ────────────────────────────────────────────────

def detect_language(text: str) -> str:
    """
    Simple script-based language detection.
    Returns ISO 639-1 code.
    """
    # Devanagari range: U+0900–U+097F
    devanagari = sum(1 for c in text if "\u0900" <= c <= "\u097f")
    # Bengali: U+0980–U+09FF
    bengali = sum(1 for c in text if "\u0980" <= c <= "\u09ff")
    # Tamil: U+0B80–U+0BFF
    tamil = sum(1 for c in text if "\u0b80" <= c <= "\u0bff")
    # Telugu: U+0C00–U+0C7F
    telugu = sum(1 for c in text if "\u0c00" <= c <= "\u0c7f")

    total = len(text)
    if total == 0:
        return "en"
    if devanagari / total > 0.3:
        return "hi"
    if bengali / total > 0.3:
        return "bn"
    if tamil / total > 0.3:
        return "ta"
    if telugu / total > 0.3:
        return "te"
    return "en"


def normalize_text(text: str) -> str:
    """Remove excessive whitespace, normalize punctuation."""
    text = re.sub(r"\s+", " ", text.strip())
    return text


# ── Claim extraction ──────────────────────────────────────────────────

async def extract_claims(text: str) -> List[ExtractedClaim]:
    """
    Use LLM to extract verifiable claims from input text.
    Returns list of ExtractedClaim objects.
    """
    llm = _get_llm()
    lang = detect_language(text)
    normalized = normalize_text(text)
    checksum = hashlib.sha256(normalized.encode()).hexdigest()[:16]

    response: LLMResponse = await llm.generate(
        template_id="truthshield_extract_claims",
        variables={
            "text": normalized[:2000],
            "language": lang,
        },
    )

    # Parse structured output
    raw = response.content
    claims_data = raw.get("claims", [])

    # Fallback: treat entire text as one claim
    if not claims_data:
        return [
            ExtractedClaim(
                claim_id=checksum,
                text=normalized[:500],
                entities=[],
                claim_type="other",
                language=lang,
                source_text=normalized,
                checksum=checksum,
            )
        ]

    claims = []
    for c in claims_data:
        claim_id = hashlib.sha256(c.get("text", "").encode()).hexdigest()[:12]
        claims.append(
            ExtractedClaim(
                claim_id=claim_id,
                text=c.get("text", ""),
                entities=c.get("entities", []),
                claim_type=c.get("type", "other"),
                language=lang,
                source_text=normalized,
                checksum=checksum,
            )
        )
    return claims


# ── Evidence retrieval ────────────────────────────────────────────────

async def retrieve_evidence(claim: ExtractedClaim, top_k: int = 5) -> List[Evidence]:
    """
    Retrieve evidence from PolicyLens docs + labeled seeds.
    """
    retriever = _get_retriever()
    results = retriever.retrieve(
        claim.text,
        namespace="truthshield",
        top_k=top_k,
    )

    evidence = []
    for i, r in enumerate(results):
        evidence.append(
            Evidence(
                source_id=r.get("chunk_id", f"src_{i}"),
                source_type=r.get("source_type", "seed"),
                excerpt=r.get("text", "")[:400],
                relevance=r.get("score", 0.5),
                url=r.get("url"),
            )
        )
    return evidence


# ── Verdict generation ────────────────────────────────────────────────

def _bucket_score(score: float) -> str:
    for label, (low, high) in VERDICT_BUCKETS.items():
        if low <= score < high:
            return label
    return "unverifiable"


async def generate_verdict(
    claim: ExtractedClaim,
    evidence: List[Evidence],
) -> Verdict:
    """
    Generate a verdict for a claim given retrieved evidence.
    Abstains if evidence is insufficient (relevance < 0.3).
    """
    llm = _get_llm()

    # Check if we have usable evidence
    strong_evidence = [e for e in evidence if e.relevance >= 0.3]

    if not strong_evidence:
        # Must abstain
        return Verdict(
            claim_id=claim.claim_id,
            label="unverifiable",
            confidence=0.0,
            reasoning="Insufficient evidence found in indexed sources. Cannot verify or refute this claim.",
            evidence=evidence,
            limitations=STANDARD_LIMITATIONS,
            priority_score=0.3,
            abstained=True,
        )

    context = "\n\n".join(
        f"[Source {i+1} | type={e.source_type} | relevance={e.relevance:.2f}]:\n{e.excerpt}"
        for i, e in enumerate(strong_evidence)
    )

    response: LLMResponse = await llm.generate(
        template_id="truthshield_verdict",
        variables={
            "claim": claim.text,
            "claim_type": claim.claim_type,
            "language": claim.language,
            "context": context,
            "num_sources": len(strong_evidence),
        },
    )

    raw = response.content
    score = float(raw.get("support_score", 0.5))
    label = _bucket_score(score)
    reasoning = raw.get("reasoning", "No reasoning provided")
    confidence = float(raw.get("confidence", 0.5))

    # Enforce: never label as "false" directly
    if label in ("contradicted", "likely_false") and confidence < 0.6:
        label = "unverifiable"
        reasoning += "\n[Note: Confidence below threshold — downgraded to unverifiable]"

    return Verdict(
        claim_id=claim.claim_id,
        label=label,
        confidence=confidence,
        reasoning=reasoning,
        evidence=evidence,
        limitations=STANDARD_LIMITATIONS,
        priority_score=float(raw.get("priority_score", 0.5)),
        abstained=False,
    )


# ── Priority computation ──────────────────────────────────────────────

def compute_priority(
    velocity: float,     # shares/hour at detection time, 0–1 normalized
    harm_score: float,   # 0–1 (health > financial > political > other)
    confidence: float,   # verdict confidence, 0–1
) -> float:
    """
    Priority = 0.4 * velocity + 0.4 * harm_score + 0.2 * confidence
    Returns 0.0 – 1.0
    """
    return max(0.0, min(1.0, 0.4 * velocity + 0.4 * harm_score + 0.2 * confidence))


# ── Full pipeline ──────────────────────────────────────────────────────

async def process_text(
    text: str,
    source_url: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Full TruthShield text pipeline:
    1. Detect language + normalize
    2. Extract claims
    3. Retrieve evidence per claim
    4. Generate verdict per claim
    Returns list of verdicts.
    """
    claims = await extract_claims(text)
    verdicts = []

    for claim in claims:
        evidence = await retrieve_evidence(claim)
        verdict = await generate_verdict(claim, evidence)
        verdicts.append(verdict.to_dict())

    return {
        "source_url": source_url,
        "language": detect_language(text),
        "claims_found": len(claims),
        "verdicts": verdicts,
        "processed_at": datetime.utcnow().isoformat(),
    }

