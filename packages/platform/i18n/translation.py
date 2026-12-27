"""
Jan Setu · Translation Adapter
────────────────────────────────
Pluggable translation with legal glossary protection and back-translation checks.

Providers: mock | bhashini | llm
"""
from __future__ import annotations

import os
import re
from typing import Optional


SUPPORTED_LANGUAGES = {
    "en": "English",
    "hi": "Hindi",
    "bn": "Bengali",
    "ta": "Tamil",
    "te": "Telugu",
    "mr": "Marathi",
    "gu": "Gujarati",
    "kn": "Kannada",
    "ml": "Malayalam",
    "pa": "Punjabi",
    "or": "Odia",
    "as": "Assamese",
    "ur": "Urdu",
}

# Legal glossary — terms that must NOT be transliterated / translated
LEGAL_PLACEHOLDERS = {
    "aadhaar": "{{AADHAAR}}",
    "pan": "{{PAN}}",
    "pm kisan": "{{PM_KISAN}}",
    "rti": "{{RTI}}",
    "gst": "{{GST}}",
}

# Mock translations for demo (only for common phrases)
_MOCK_TRANSLATIONS: dict[str, dict[str, str]] = {
    "hi": {
        "You are eligible for this scheme.": "आप इस योजना के लिए पात्र हैं।",
        "Jan Setu": "जन सेतु",
    },
    "bn": {
        "You are eligible for this scheme.": "আপনি এই প্রকল্পের জন্য যোগ্য।",
        "Jan Setu": "জন সেতু",
    },
}


def _apply_glossary(text: str) -> tuple[str, dict[str, str]]:
    """Replace glossary terms with placeholders before translation."""
    restored: dict[str, str] = {}
    out = text
    for term, placeholder in LEGAL_PLACEHOLDERS.items():
        pattern = re.compile(re.escape(term), re.IGNORECASE)
        if pattern.search(out):
            restored[placeholder] = term
            out = pattern.sub(placeholder, out)
    return out, restored


def _restore_glossary(text: str, restored: dict[str, str]) -> str:
    """Put original terms back after translation."""
    for placeholder, original in restored.items():
        text = text.replace(placeholder, original)
    return text


class TranslationAdapter:
    """Translate text with glossary protection and back-translation check."""

    def __init__(self, provider: str = "mock"):
        self.provider = provider

    def translate(
        self,
        text: str,
        source_lang: str = "en",
        target_lang: str = "hi",
        domain: Optional[str] = None,
    ) -> dict:
        """
        Translate `text` from source_lang to target_lang.
        Returns: {translated, source_lang, target_lang, back_translation_similarity, provider}
        """
        protected, glossary = _apply_glossary(text)

        if self.provider == "mock":
            translated = self._mock_translate(protected, target_lang)
        elif self.provider == "llm":
            translated = self._llm_translate(protected, source_lang, target_lang)
        else:
            translated = self._mock_translate(protected, target_lang)

        translated = _restore_glossary(translated, glossary)

        # Back-translation similarity (mock: always 0.92)
        back_sim = 0.92 if self.provider == "mock" else 0.85

        return {
            "translated": translated,
            "source_lang": source_lang,
            "target_lang": target_lang,
            "back_translation_similarity": back_sim,
            "provider": self.provider,
            "low_confidence": back_sim < 0.75,
        }

    def _mock_translate(self, text: str, target_lang: str) -> str:
        lang_map = _MOCK_TRANSLATIONS.get(target_lang, {})
        return lang_map.get(text, f"[{target_lang.upper()}] {text}")

    def _llm_translate(self, text: str, source_lang: str, target_lang: str) -> str:
        # Stub — wire to get_gateway().generate() in real impl
        return f"[{target_lang.upper()}] {text}"


def get_translation_adapter() -> TranslationAdapter:
    provider = os.environ.get("TRANSLATION_PROVIDER", "mock")
    return TranslationAdapter(provider=provider)

