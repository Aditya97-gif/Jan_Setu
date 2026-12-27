"""
Jan Setu · Speech Adapters — TTS & STT
──────────────────────────────────────
Text-to-speech and speech-to-text adapters.
Mock mode: returns empty audio stub. Real mode: Bhashini / Sarvam API.
"""
from __future__ import annotations

import os
import uuid
from typing import Any, Dict, Optional


class TTSAdapter:
    """Text-to-Speech synthesis."""

    _SUPPORTED_LANGS = {"hi", "en", "bn", "ta", "te", "mr", "gu", "kn", "ml", "pa", "or", "as", "ur"}

    def __init__(self, provider: Optional[str] = None):
        if provider is not None:
            self.provider = provider
            self._mock = provider == "mock"
        else:
            env_p = os.environ.get("TTS_PROVIDER", "mock")
            self._mock = os.environ.get("MOCK_TTS", "true").lower() != "false" or env_p == "mock"
            self.provider = "mock" if self._mock else env_p

    async def synthesize(
        self,
        text: str,
        lang: str = "hi",
        voice_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Synthesize speech from text.
        Returns: {audio_key, duration_secs, lang, format, file_size_bytes}
        """
        if self._mock:
            stub_key = f"audio/mock/{uuid.uuid4()}.mp3"
            return {
                "audio_key": stub_key,
                "duration_secs": max(1.0, len(text) / 15.0),
                "lang": lang,
                "format": "mp3",
                "file_size_bytes": 0,
                "mock": True,
            }

        bhashini_key = os.environ.get("BHASHINI_API_KEY", "")
        if bhashini_key:
            return await self._call_bhashini(text, lang, bhashini_key)

        sarvam_key = os.environ.get("SARVAM_API_KEY", "")
        if sarvam_key:
            return await self._call_sarvam(text, lang, sarvam_key)

        stub_key = f"audio/fallback/{uuid.uuid4()}.mp3"
        return {"audio_key": stub_key, "duration_secs": 1.0, "lang": lang, "format": "mp3", "mock": True}

    async def _call_bhashini(self, text: str, lang: str, api_key: str) -> Dict:
        return {"audio_key": "audio/bhashini/stub.mp3", "duration_secs": 2.0, "lang": lang, "format": "mp3"}

    async def _call_sarvam(self, text: str, lang: str, api_key: str) -> Dict:
        return {"audio_key": "audio/sarvam/stub.mp3", "duration_secs": 2.0, "lang": lang, "format": "mp3"}


class STTAdapter:
    """Speech-to-Text transcription."""

    def __init__(self, provider: Optional[str] = None):
        if provider is not None:
            self.provider = provider
            self._mock = provider == "mock"
        else:
            env_p = os.environ.get("STT_PROVIDER", "mock")
            self._mock = os.environ.get("MOCK_TTS", "true").lower() != "false" or env_p == "mock"
            self.provider = "mock" if self._mock else env_p

    async def transcribe(self, audio_bytes: bytes, lang: str = "hi") -> Dict[str, Any]:
        """Transcribe audio to text."""
        if self._mock:
            return {
                "text": "[Mock transcription] मुझे पोटहोल की शिकायत दर्ज करनी है।",
                "confidence": 0.92,
                "lang": lang,
                "mock": True,
            }
        return {"text": "", "confidence": 0.0, "lang": lang}


def get_stt_adapter() -> STTAdapter:
    provider = os.environ.get("STT_PROVIDER", "mock")
    return STTAdapter(provider=provider)


def get_tts_adapter() -> TTSAdapter:
    provider = os.environ.get("TTS_PROVIDER", "mock")
    return TTSAdapter(provider=provider)
