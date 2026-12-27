"""
Jan Setu · PolicyLens Pipeline
────────────────────────────────
Full pipeline: ingest → chunk → extract → translate → audio → eligibility → Q&A.
Runs in mock mode when MOCK_LLM=True (zero API keys required).
"""
from __future__ import annotations

import hashlib
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

# Platform packages
try:
    from packages.platform.llm.gateway import LLMGateway, LLMResponse
    from packages.platform.rag import RAGRetriever, MockRetriever, CitationVerifier
    from packages.platform.i18n.translation import TranslationAdapter
    from packages.platform.speech.adapters import TTSAdapter
    from packages.platform.ocr import OCRAdapter
    from packages.policylens.eligibility import compile_rules, evaluate as eval_eligibility
except ImportError:
    # Fallback for environments where platform packages not on sys.path
    import sys
    root = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root))
    from packages.platform.llm.gateway import LLMGateway, LLMResponse
    from packages.platform.rag import RAGRetriever, MockRetriever, CitationVerifier
    from packages.platform.i18n.translation import TranslationAdapter
    from packages.platform.speech.adapters import TTSAdapter
    from packages.platform.ocr import OCRAdapter
    from packages.policylens.eligibility import compile_rules, evaluate as eval_eligibility


# ── Module-level singletons (lazy-initialised) ────────────────────────

_llm: Optional[LLMGateway] = None
_retriever: Optional[RAGRetriever] = None
_translator: Optional[TranslationAdapter] = None
_tts: Optional[TTSAdapter] = None
_ocr: Optional[OCRAdapter] = None
_verifier: Optional[CitationVerifier] = None


def _get_llm() -> LLMGateway:
    global _llm
    if _llm is None:
        _llm = LLMGateway()
    return _llm


def _get_retriever() -> RAGRetriever:
    global _retriever
    if _retriever is None:
        _retriever = MockRetriever()
    return _retriever


def _get_translator() -> TranslationAdapter:
    global _translator
    if _translator is None:
        _translator = TranslationAdapter()
    return _translator


def _get_verifier() -> CitationVerifier:
    global _verifier
    if _verifier is None:
        _verifier = CitationVerifier()
    return _verifier


# ── Chunk helpers ─────────────────────────────────────────────────────

def _clause_aware_chunk(text: str, max_chars: int = 1500) -> List[str]:
    """
    Split text into chunks at clause / section boundaries.
    Prefers splitting at numbered sections ("3.", "3.1"), then paragraphs, then sentences.
    """
    import re
    # Split on section headings first
    section_re = re.compile(r"(?m)^(?=\d+[\.\)]\s)")
    parts = section_re.split(text)
    chunks: List[str] = []
    for part in parts:
        if len(part) <= max_chars:
            if part.strip():
                chunks.append(part.strip())
        else:
            # Fall back to paragraph split
            for para in part.split("\n\n"):
                para = para.strip()
                if not para:
                    continue
                if len(para) <= max_chars:
                    chunks.append(para)
                else:
                    # Brute-force sentence split
                    sentences = re.split(r"(?<=[.!?])\s+", para)
                    buf = ""
                    for s in sentences:
                        if len(buf) + len(s) > max_chars:
                            if buf:
                                chunks.append(buf.strip())
                            buf = s
                        else:
                            buf = (buf + " " + s).strip()
                    if buf:
                        chunks.append(buf.strip())
    return [c for c in chunks if c]


# ── OCR + Ingest ──────────────────────────────────────────────────────

def ingest_text(raw_text: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
    """
    Ingest plain text: chunk it and return chunk list with metadata.
    Does NOT persist to DB — the caller (router) does that.
    """
    doc_id = str(uuid.uuid4())
    chunks = _clause_aware_chunk(raw_text)
    chunk_records = [
        {
            "chunk_index": i,
            "text": c,
            "char_count": len(c),
            "checksum": hashlib.md5(c.encode()).hexdigest(),
        }
        for i, c in enumerate(chunks)
    ]
    return {
        "doc_id": doc_id,
        "char_count": len(raw_text),
        "chunks": chunk_records,
        "metadata": metadata,
    }


async def ingest_file(file_bytes: bytes, filename: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
    """
    Ingest a file: OCR if PDF/image, then chunk.
    """
    ocr = _get_ocr()
    if filename.lower().endswith((".pdf", ".png", ".jpg", ".jpeg", ".tiff")):
        raw_text = await ocr.extract(file_bytes, filename)
    else:
        raw_text = file_bytes.decode("utf-8", errors="replace")
    return ingest_text(raw_text, {**metadata, "source_filename": filename})


def _get_ocr() -> OCRAdapter:
    global _ocr
    if _ocr is None:
        _ocr = OCRAdapter()
    return _ocr


# ── Structured extraction ─────────────────────────────────────────────

async def extract_structured(
    doc_id: str,
    chunks: List[Dict[str, Any]],
    doc_type: str = "scheme",
    language: str = "en",
) -> Dict[str, Any]:
    """
    Use LLM to extract structured explainer from document chunks.
    Returns: {summary, benefits, eligibility_criteria, deadlines, contacts, citations}
    """
    llm = _get_llm()
    combined_text = "\n\n".join(c["text"] for c in chunks[:8])  # first 8 chunks
    response: LLMResponse = await llm.generate(
        template_id="policylens_extract",
        variables={
            "doc_id": doc_id,
            "doc_type": doc_type,
            "language": language,
            "text_snippet": combined_text[:3000],
        },
    )
    result = response.content
    # Verify citations
    verifier = _get_verifier()
    result = verifier.verify_and_flag(result, combined_text)
    return {
        "doc_id": doc_id,
        "language": language,
        "extraction": result,
        "model": response.model,
        "tokens_used": response.tokens_used,
    }


# ── Translation ───────────────────────────────────────────────────────

async def translate_explainer(
    explainer_text: str,
    source_lang: str = "en",
    target_lang: str = "hi",
    doc_type: str = "scheme",
) -> Dict[str, Any]:
    """
    Translate an explainer to the target language using glossary protection.
    """
    translator = _get_translator()
    result = translator.translate(
        text=explainer_text,
        source_lang=source_lang,
        target_lang=target_lang,
        domain=doc_type,
    )
    return result


# ── Audio generation ──────────────────────────────────────────────────

async def generate_audio(
    text: str,
    lang: str = "hi",
    voice_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Generate TTS audio for the explainer text.
    Returns: {audio_key, duration_secs, lang, format}
    """
    tts = _get_tts()
    result = await tts.synthesize(text=text, lang=lang, voice_id=voice_id)
    return result


def _get_tts() -> TTSAdapter:
    global _tts
    if _tts is None:
        _tts = TTSAdapter()
    return _tts


# ── Eligibility ───────────────────────────────────────────────────────

def evaluate_eligibility(
    rules_json: list,
    answers: Dict[str, Any],
    handoff_service: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Compile and evaluate eligibility rules against citizen answers.
    """
    rules = compile_rules(rules_json)
    result = eval_eligibility(rules, answers, handoff_service=handoff_service)
    return {
        "eligible": result.eligible,
        "score": result.score,
        "reasons": result.reasons,
        "failed_rules": result.failed_rules,
        "passed_rules": result.passed_rules,
        "missing_fields": result.missing_fields,
        "handoff_available": result.handoff_available,
        "handoff_service": result.handoff_service,
    }


# ── RAG Q&A ───────────────────────────────────────────────────────────

async def answer_question(
    doc_id: str,
    question: str,
    lang: str = "en",
    chunks: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    RAG-based Q&A: retrieve relevant chunks → generate answer with citations.
    Every claim must be traceable to a source chunk.
    """
    retriever = _get_retriever()
    llm = _get_llm()
    verifier = _get_verifier()

    # 1. Retrieve relevant chunks
    if chunks:
        # Use provided chunks (from DB) for retrieval
        retrieved = retriever.retrieve_from_list(question, chunks, top_k=4)
    else:
        retrieved = retriever.retrieve(question, namespace=doc_id, top_k=4)

    context = "\n\n---\n\n".join(
        f"[Source {i+1}]: {c['text']}" for i, c in enumerate(retrieved)
    )

    # 2. Generate answer
    response: LLMResponse = await llm.generate(
        template_id="policylens_qa",
        variables={
            "doc_id": doc_id,
            "question": question,
            "language": lang,
            "context": context,
            "num_sources": len(retrieved),
        },
    )

    # 3. Verify citations
    answer_dict = response.content
    answer_dict = verifier.verify_and_flag(answer_dict, context)

    return {
        "question": question,
        "language": lang,
        "answer": answer_dict,
        "sources": [
            {"index": i + 1, "excerpt": c["text"][:200], "chunk_index": c.get("chunk_index", i)}
            for i, c in enumerate(retrieved)
        ],
        "model": response.model,
        "unverified_flag": answer_dict.get("unverified_claims", False),
    }

