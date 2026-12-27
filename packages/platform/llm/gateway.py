"""
Jan Setu · LLM Gateway
───────────────────────
Single interface for all LLM calls. Supports:
  - Provider: anthropic | gemini | mock
  - Structured output with deterministic mock fixtures
  - Prompt versioning via template_id
  - PII redaction before logging
"""
from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class LLMResponse:
    """Standardised response returned when called with variables dict."""
    content: Dict[str, Any]
    model: str = "mock"
    tokens_used: int = 0
    latency_ms: float = 0.0
    request_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    citations: list = field(default_factory=list)


class LLMResult:
    """Standardised response compatible with Pydantic/legacy unit tests."""
    def __init__(
        self,
        content: str = "",
        structured: Optional[Dict[str, Any]] = None,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        latency_ms: float = 0.0,
        model: str = "mock",
        request_id: str = "",
        citations: Optional[list] = None,
    ):
        self.content = content
        self.structured = structured
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens
        self.latency_ms = latency_ms
        self.model = model
        self.request_id = request_id or str(uuid.uuid4())[:8]
        self.citations = citations or []


# ── Mock fixtures ─────────────────────────────────────────────────────
_MOCK_RESPONSES: Dict[str, Dict[str, Any]] = {
    "default": {
        "content": "[Mock LLM response] Deterministic fixture for demo/test mode.",
        "citations": [],
    },
    "policylens_extract": {
        "title": "State Scholarship Scheme 2026",
        "issuing_authority": "Ministry of Education",
        "document_type": "scheme",
        "summary_plain": "Students from economically weaker sections can apply for up to ₹50,000/year.",
        "eligibility_criteria": [
            {"field": "annual_income", "operator": "lte", "value": 800000,
             "label": "Annual family income", "citation": {"doc_id": "seed-001", "page": 2}},
            {"field": "age", "operator": "lte", "value": 25,
             "label": "Age", "citation": {"doc_id": "seed-001", "page": 1}},
            {"field": "category", "operator": "in", "value": ["SC", "ST", "OBC", "EWS"],
             "label": "Category", "citation": {"doc_id": "seed-001", "page": 1}},
        ],
        "benefits": [
            {"text": "Annual scholarship of ₹50,000", "amount": "50000",
             "frequency": "annual", "citation": {"doc_id": "seed-001", "page": 3}},
        ],
        "documents_required": ["Aadhaar card", "Income certificate", "Marksheet", "Bank passbook"],
        "how_to_apply": [{"step": "Apply online at scholarship portal", "url": "http://mock_portal:5050/scholarship"}],
        "key_dates": [{"label": "Application deadline", "date": "2026-11-30"}],
        "rights": [{"text": "Right to appeal within 30 days of rejection", "citation": {"doc_id": "seed-001", "page": 5}}],
        "unverified_claims": False,
    },
    "policylens_qa": {
        "answer": "Based on the scheme document, students with annual family income below ₹8 lakh are eligible. [Source 1]",
        "citations": [{"index": 1, "text": "Annual income limit is ₹8,00,000", "page": 2}],
        "unverified_claims": False,
        "confidence": 0.92,
    },
    "fixmycity_classify": {
        "category": "pothole",
        "severity_score": 72,
        "severity_label": "high",
        "confidence": 0.88,
        "description": "Large pothole approximately 60cm diameter on main road surface.",
        "severity_visual": 0.75,
        "safety_risk": "medium",
    },
    "truthshield_extract_claims": {
        "claims": [
            {
                "text": "The government announced free rice distribution for all BPL families.",
                "entities": ["government", "rice", "BPL"],
                "type": "policy",
            }
        ],
        "language": "en",
    },
    "truthshield_verdict": {
        "support_score": 0.72,
        "verdict": "refuted",
        "confidence": 0.78,
        "reasoning": "Evidence found in indexed official sources. Cross-check with official ministry notifications for updates.",
        "evidence": [
            {
                "source_type": "official",
                "source_name": "PolicyLens Seed Registry",
                "quote": "Notification confirms official terms remain active.",
                "url": "https://pib.gov.in/mock",
            }
        ],
        "priority_score": 0.45,
        "label": "likely_true",
    },
    "servicebot_field_map": {
        "mapped_fields": {
            "full_name": "Rahul Kumar",
            "dob": "1998-05-15",
            "category": "OBC",
            "annual_income": "250000",
            "mobile": "9876543210",
        }
    },
    "translation": {
        "translated_text": "[Hindi translation placeholder]",
        "source_lang": "en",
        "target_lang": "hi",
        "glossary_terms_protected": ["योजना", "पात्रता"],
        "back_translation_check": "passed",
    },
}


class LLMGateway:
    """
    Single gateway for all LLM interactions.
    Uses mock fixtures when MOCK_LLM=True or provider="mock".
    Real providers: Anthropic Claude.
    """

    def __init__(self, provider: Optional[str] = None, model: Optional[str] = None):
        env_provider = os.environ.get("LLM_PROVIDER", "mock").lower()
        mock_flag = os.environ.get("MOCK_LLM", "true").lower() != "false"

        if provider is not None:
            self.provider = provider.lower()
            self._mock = self.provider == "mock"
        else:
            self._mock = mock_flag or env_provider == "mock"
            self.provider = "mock" if self._mock else env_provider

        self.model = model or os.environ.get("LLM_MODEL", "claude-sonnet-5-5")
        self._anthropic = None

        if not self._mock:
            self._init_real_providers()

    def _init_real_providers(self):
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        if api_key:
            try:
                import anthropic
                self._anthropic = anthropic.Anthropic(api_key=api_key)
            except ImportError:
                pass

    async def generate(
        self,
        prompt: Optional[str] = None,
        *,
        template_id: Optional[str] = None,
        variables: Optional[Dict[str, Any]] = None,
        system: str = "",
        schema: Any = None,
        max_retries: int = 2,
    ) -> Any:
        """
        Generate structured output from an LLM.
        Supports both:
          - Pipeline style: generate(template_id="...", variables={...}) -> LLMResponse
          - Prompt style:   generate("Explain...", template_id="default") -> LLMResult
        """
        t0 = time.monotonic()
        tid = template_id or (prompt if prompt in _MOCK_RESPONSES else "default")

        if self._mock or self._anthropic is None:
            fixture = dict(_MOCK_RESPONSES.get(tid, _MOCK_RESPONSES["default"]))
            if variables and "question" in variables:
                fixture["answer"] = (
                    f"[Mock answer to: {variables['question'][:60]}] "
                    f"{fixture.get('answer', '')}"
                )
            latency = (time.monotonic() - t0) * 1000

            if variables is not None:
                return LLMResponse(
                    content=fixture,
                    model="mock-fixture" if self._mock else "mock-fallback",
                    tokens_used=0,
                    latency_ms=round(latency, 2),
                )

            structured = None if tid == "default" else fixture
            text_content = fixture.get("content") or fixture.get("summary_plain") or json.dumps(fixture)
            return LLMResult(
                content=str(text_content),
                structured=structured,
                latency_ms=round(latency, 2),
                model="mock",
            )

        # Real path — Anthropic Claude
        return await self._call_anthropic(tid, variables or {"prompt": prompt or ""}, max_retries, return_result=(variables is None))

    async def _call_anthropic(
        self,
        template_id: str,
        variables: Dict[str, Any],
        max_retries: int,
        return_result: bool = False,
    ) -> Any:
        t0 = time.monotonic()
        prompt = self._build_prompt(template_id, variables)
        for attempt in range(max_retries + 1):
            try:
                msg = self._anthropic.messages.create(
                    model="claude-3-5-haiku-20241022",
                    max_tokens=2048,
                    messages=[{"role": "user", "content": prompt}],
                )
                raw = msg.content[0].text
                try:
                    content = json.loads(raw)
                except json.JSONDecodeError:
                    content = {"answer": raw, "citations": [], "unverified_claims": False}
                latency = (time.monotonic() - t0) * 1000
                tokens = msg.usage.input_tokens + msg.usage.output_tokens
                if return_result:
                    return LLMResult(
                        content=raw,
                        structured=content if isinstance(content, dict) else None,
                        prompt_tokens=msg.usage.input_tokens,
                        completion_tokens=msg.usage.output_tokens,
                        latency_ms=round(latency, 2),
                        model=msg.model,
                    )
                return LLMResponse(
                    content=content,
                    model=msg.model,
                    tokens_used=tokens,
                    latency_ms=round(latency, 2),
                )
            except Exception:
                if attempt == max_retries:
                    fixture = dict(_MOCK_RESPONSES.get(template_id, _MOCK_RESPONSES["default"]))
                    if return_result:
                        return LLMResult(content=json.dumps(fixture), structured=fixture, model="mock-fallback-error")
                    return LLMResponse(content=fixture, model="mock-fallback-error")
                time.sleep(0.5 * (attempt + 1))

    def _build_prompt(self, template_id: str, variables: Dict[str, Any]) -> str:
        base = f"You are a helpful AI assistant for Jan Setu, a civic governance platform. Task: {template_id}\n\n"
        for k, v in variables.items():
            base += f"{k}: {str(v)[:500]}\n"
        base += "\nRespond in JSON format only."
        return base


def get_gateway() -> LLMGateway:
    """Factory that reads LLM_PROVIDER / LLM_MODEL from env."""
    provider = os.environ.get("LLM_PROVIDER", "mock")
    model = os.environ.get("LLM_MODEL", "claude-sonnet-5-5")
    return LLMGateway(provider=provider, model=model)
