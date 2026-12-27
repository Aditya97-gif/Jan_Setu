"""Unit tests — Translation adapter."""
import pytest
from packages.platform.i18n.translation import TranslationAdapter, _apply_glossary, _restore_glossary


def test_mock_translation_hi():
    adapter = TranslationAdapter(provider="mock")
    result = adapter.translate("You are eligible for this scheme.", target_lang="hi")
    assert result["translated"]
    assert result["target_lang"] == "hi"
    assert "back_translation_similarity" in result


def test_glossary_protection():
    text = "The GST rate applies to all PM Kisan beneficiaries with Aadhaar registration."
    protected, restored = _apply_glossary(text)
    assert "{{GST}}" in protected
    assert "{{PM_KISAN}}" in protected
    assert "{{AADHAAR}}" in protected
    # Restore
    restored_text = _restore_glossary(protected, restored)
    assert "gst" in restored_text.lower()
    assert "pm kisan" in restored_text.lower()


def test_back_translation_flag():
    adapter = TranslationAdapter(provider="mock")
    result = adapter.translate("Test", target_lang="bn")
    assert not result["low_confidence"]  # mock always returns 0.92

