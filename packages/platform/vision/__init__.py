"""
Jan Setu · Vision Adapter
──────────────────────────
Image classification for civic issues using vision models.
Mock mode: deterministic fixtures. Real mode: Gemini Vision API.
"""
from __future__ import annotations

import os
import hashlib
from typing import Any, Dict


class VisionAdapter:
    """Classify images for civic issues and media forensics."""

    _MOCK_CIVIC = {
        "category": "pothole",
        "confidence": 0.88,
        "description": "Large pothole approximately 60cm diameter on main road surface. Road surface severely damaged.",
        "severity_visual": 0.75,
        "safety_risk": "medium",
        "secondary_issues": ["road_damage"],
    }

    _MOCK_FORENSICS = {
        "authenticity_signals": ["No editing software detected in EXIF"],
        "risk_level": "low",
        "confidence": 0.82,
    }

    def __init__(self):
        self._mock = os.environ.get("MOCK_LLM", "true").lower() != "false"

    async def classify(
        self,
        image_bytes: bytes,
        task: str = "civic_issue",
    ) -> Dict[str, Any]:
        """
        Classify image content.
        task: "civic_issue" | "media_forensics"
        Returns structured classification result.
        """
        if self._mock:
            if task == "civic_issue":
                # Vary response slightly by image hash for demo realism
                h = int(hashlib.md5(image_bytes[:64]).hexdigest()[:4], 16)
                cats = ["pothole", "garbage", "streetlight", "water_leakage", "open_drain"]
                result = dict(self._MOCK_CIVIC)
                result["category"] = cats[h % len(cats)]
                result["severity_visual"] = 0.4 + (h % 50) / 100
                return result
            return dict(self._MOCK_FORENSICS)

        # Real path — Gemini Vision
        try:
            import google.generativeai as genai
            genai.configure(api_key=os.environ.get("GEMINI_API_KEY", ""))
            model = genai.GenerativeModel("gemini-1.5-flash")
            import PIL.Image
            import io
            img = PIL.Image.open(io.BytesIO(image_bytes))
            prompt = (
                "Classify this civic issue image. Return JSON with: "
                "category (pothole/garbage/streetlight/water_leakage/open_drain/noise/encroachment/tree_hazard/other), "
                "confidence (0-1), description (string), severity_visual (0-1), safety_risk (low/medium/high)."
            )
            resp = model.generate_content([prompt, img])
            import json
            return json.loads(resp.text)
        except Exception:
            return dict(self._MOCK_CIVIC)
