"""Unit tests — LLM Gateway."""
import pytest
from packages.platform.llm.gateway import LLMGateway, LLMResult


def test_mock_gateway_default():
    gw = LLMGateway(provider="mock")
    import asyncio
    result = asyncio.get_event_loop().run_until_complete(
        gw.generate("Explain this scheme", template_id="default")
    )
    assert isinstance(result, LLMResult)
    assert result.model == "mock"
    assert result.content


def test_mock_gateway_policylens():
    gw = LLMGateway(provider="mock")
    import asyncio
    result = asyncio.get_event_loop().run_until_complete(
        gw.generate("Extract from document", template_id="policylens_extract")
    )
    assert result.structured is not None
    assert "eligibility_criteria" in result.structured


def test_mock_gateway_fixmycity():
    gw = LLMGateway(provider="mock")
    import asyncio
    result = asyncio.get_event_loop().run_until_complete(
        gw.generate("Classify this image", template_id="fixmycity_classify")
    )
    assert result.structured is not None
    assert result.structured["severity_label"] in ("low", "medium", "high", "critical")


def test_mock_gateway_truthshield():
    gw = LLMGateway(provider="mock")
    import asyncio
    result = asyncio.get_event_loop().run_until_complete(
        gw.generate("Is this claim true?", template_id="truthshield_verdict")
    )
    assert result.structured is not None
    assert result.structured["verdict"] in ("supported", "refuted", "misleading", "unverifiable", "outdated", "satire")
    assert len(result.structured["evidence"]) > 0

