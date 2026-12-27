"""
Jan Setu · TruthShield — Media Forensics
─────────────────────────────────────────
Multi-detector ensemble for image/video authenticity analysis.

Detectors:
- ELADetector: Error Level Analysis (PIL-based, no ML)
- PHashDetector: Perceptual hash + duplicate detection
- MetadataDetector: EXIF extraction
- C2PADetector: Content credentials manifest check (stub)
- EnsembleDetector: Weighted fusion with bucketed labels

SAFETY: Results are always bucketed labels with confidence ranges.
        Never hard-label media "FAKE" — always show limitations.
"""
from __future__ import annotations

import hashlib
import io
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

try:
    from PIL import Image, ImageChops, ImageEnhance
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


# ── Result types ──────────────────────────────────────────────────────

VERDICT_BUCKETS = {
    "authentic":           (0.0, 0.25),
    "likely_authentic":    (0.25, 0.45),
    "uncertain":           (0.45, 0.60),
    "likely_manipulated":  (0.60, 0.80),
    "highly_suspicious":   (0.80, 1.01),
}


@dataclass
class DetectorResult:
    detector: str
    score: float            # 0.0 (clean) – 1.0 (manipulated)
    confidence: float       # detector's self-assessed confidence
    evidence: Dict[str, Any] = field(default_factory=dict)
    version: str = "1.0"
    error: Optional[str] = None


@dataclass
class EnsembleResult:
    score: float
    label: str              # one of VERDICT_BUCKETS keys
    confidence: float
    limitations: List[str]
    detector_results: List[DetectorResult]
    phash: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    analyzed_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "score": round(self.score, 4),
            "label": self.label,
            "confidence": round(self.confidence, 4),
            "limitations": self.limitations,
            "detectors": [
                {
                    "name": r.detector,
                    "score": round(r.score, 4),
                    "confidence": round(r.confidence, 4),
                    "evidence": r.evidence,
                    "error": r.error,
                }
                for r in self.detector_results
            ],
            "phash": self.phash,
            "metadata": self.metadata,
            "analyzed_at": self.analyzed_at,
        }


def _bucket_score(score: float) -> str:
    for label, (low, high) in VERDICT_BUCKETS.items():
        if low <= score < high:
            return label
    return "uncertain"


# ── Abstract base ─────────────────────────────────────────────────────

class BaseDetector(ABC):
    name: str = "base"
    weight: float = 1.0

    @abstractmethod
    async def analyze(self, media_bytes: bytes, media_type: str = "image") -> DetectorResult:
        ...


# ── ELA Detector ──────────────────────────────────────────────────────

class ELADetector(BaseDetector):
    """
    Error Level Analysis: compress-and-compare to detect edited regions.
    High ELA variance in uniform areas suggests manipulation.
    """
    name = "ela"
    weight = 2.0

    async def analyze(self, media_bytes: bytes, media_type: str = "image") -> DetectorResult:
        if not PIL_AVAILABLE:
            return DetectorResult(self.name, 0.5, 0.3, error="PIL not installed")
        if media_type not in ("image", "image/jpeg", "image/png", "image/jpg"):
            return DetectorResult(self.name, 0.5, 0.2, error=f"ELA: unsupported media type {media_type}")

        try:
            original = Image.open(io.BytesIO(media_bytes)).convert("RGB")
            # Save with high compression to temp buffer
            buf = io.BytesIO()
            original.save(buf, format="JPEG", quality=90)
            buf.seek(0)
            compressed = Image.open(buf).convert("RGB")

            # ELA = amplified difference
            ela = ImageChops.difference(original, compressed)
            ela = ImageEnhance.Brightness(ela).enhance(10)

            pixels = list(ela.getdata())
            # Mean brightness of ELA image
            mean_ela = sum(sum(p) / 3.0 for p in pixels) / max(len(pixels), 1)
            # Normalize to 0–1 (mean ELA > 20 is suspicious)
            score = min(1.0, mean_ela / 40.0)

            # Variance (high variance in smooth regions is suspicious)
            variance = sum((sum(p) / 3.0 - mean_ela) ** 2 for p in pixels) / max(len(pixels), 1)
            variance_factor = min(1.0, math.sqrt(variance) / 30.0)

            combined = 0.6 * score + 0.4 * variance_factor

            return DetectorResult(
                detector=self.name,
                score=combined,
                confidence=0.65,
                evidence={
                    "mean_ela": round(mean_ela, 2),
                    "variance": round(variance, 2),
                    "image_size": original.size,
                },
            )
        except Exception as e:
            return DetectorResult(self.name, 0.5, 0.2, error=str(e))


# ── PHash Detector ────────────────────────────────────────────────────

class PHashDetector(BaseDetector):
    """
    Perceptual hash: check if media matches known manipulated/recycled hashes.
    """
    name = "phash"
    weight = 1.5

    def __init__(self, known_bad_hashes: Optional[List[str]] = None):
        self._known_bad = set(known_bad_hashes or [])

    @staticmethod
    def compute_phash(img_bytes: bytes) -> Optional[str]:
        """Compute 64-bit perceptual hash."""
        if not PIL_AVAILABLE:
            # Fallback: MD5 of raw bytes (not perceptual but deterministic)
            return hashlib.md5(img_bytes).hexdigest()[:16]
        try:
            img = Image.open(io.BytesIO(img_bytes)).convert("L").resize((8, 8), Image.LANCZOS)
            pixels = list(img.getdata())
            avg = sum(pixels) / len(pixels)
            bits = "".join("1" if p > avg else "0" for p in pixels)
            hex_hash = format(int(bits, 2), "016x")
            return hex_hash
        except Exception:
            return hashlib.md5(img_bytes).hexdigest()[:16]

    async def analyze(self, media_bytes: bytes, media_type: str = "image") -> DetectorResult:
        phash = self.compute_phash(media_bytes)
        is_known_bad = phash in self._known_bad
        score = 0.9 if is_known_bad else 0.1
        confidence = 0.95 if is_known_bad else 0.5
        return DetectorResult(
            detector=self.name,
            score=score,
            confidence=confidence,
            evidence={
                "phash": phash,
                "matched_known_bad": is_known_bad,
            },
        )


# ── Metadata Detector ─────────────────────────────────────────────────

class MetadataDetector(BaseDetector):
    """
    EXIF metadata analysis: missing/suspicious metadata is a weak signal.
    """
    name = "metadata"
    weight = 0.5

    async def analyze(self, media_bytes: bytes, media_type: str = "image") -> DetectorResult:
        evidence: Dict[str, Any] = {}
        score = 0.3  # neutral default
        flags = []

        if PIL_AVAILABLE:
            try:
                img = Image.open(io.BytesIO(media_bytes))
                exif_data = img._getexif() if hasattr(img, "_getexif") else None
                if exif_data:
                    # Tag 36867 = DateTimeOriginal, 272 = Model, 271 = Make
                    dt_orig = exif_data.get(36867)
                    make = exif_data.get(271, "")
                    model = exif_data.get(272, "")
                    software = exif_data.get(305, "")

                    evidence.update({
                        "datetime_original": dt_orig,
                        "camera_make": make,
                        "camera_model": model,
                        "software": software,
                    })

                    if software and any(s in str(software).lower() for s in ["photoshop", "gimp", "lightroom", "affinity"]):
                        flags.append(f"Editing software detected: {software}")
                        score = 0.7
                    if not dt_orig:
                        flags.append("Missing DateTimeOriginal EXIF")
                        score = max(score, 0.4)
                else:
                    flags.append("No EXIF data found")
                    score = 0.4
                evidence["format"] = img.format
                evidence["mode"] = img.mode
            except Exception as e:
                evidence["error"] = str(e)

        evidence["flags"] = flags
        return DetectorResult(
            detector=self.name,
            score=score,
            confidence=0.4,
            evidence=evidence,
        )


# ── C2PA Detector ─────────────────────────────────────────────────────

class C2PADetector(BaseDetector):
    """
    Content Credentials (C2PA) manifest check.
    Stub — reports "no manifest" for all files unless c2patool is installed.
    """
    name = "c2pa"
    weight = 1.0

    async def analyze(self, media_bytes: bytes, media_type: str = "image") -> DetectorResult:
        # Check for C2PA magic bytes (JUMBF box in JPEG/PNG)
        # C2PA JPEG: look for JUMBF marker APP11 = FF EB
        has_c2pa = False
        if len(media_bytes) > 4:
            if media_bytes[:2] == b"\xff\xd8":  # JPEG
                has_c2pa = b"c2pa" in media_bytes[:2048]
            elif media_bytes[:8] == b"\x89PNG\r\n\x1a\n":  # PNG
                has_c2pa = b"c2pa" in media_bytes[:4096]

        if has_c2pa:
            return DetectorResult(
                detector=self.name, score=0.05, confidence=0.8,
                evidence={"c2pa_manifest": True, "note": "Content credentials present"},
            )
        return DetectorResult(
            detector=self.name, score=0.4, confidence=0.3,
            evidence={"c2pa_manifest": False, "note": "No content credentials — not conclusive"},
        )


# ── Mock Detector ─────────────────────────────────────────────────────

class MockDetector(BaseDetector):
    """Deterministic mock for all detectors — returns a fixed score."""
    name = "mock"
    weight = 1.0

    def __init__(self, fixed_score: float = 0.2, fixed_confidence: float = 0.9):
        self._score = fixed_score
        self._confidence = fixed_confidence

    async def analyze(self, media_bytes: bytes, media_type: str = "image") -> DetectorResult:
        phash = PHashDetector.compute_phash(media_bytes)
        return DetectorResult(
            detector=self.name,
            score=self._score,
            confidence=self._confidence,
            evidence={"phash": phash, "mock": True},
        )


# ── Ensemble Detector ─────────────────────────────────────────────────

class EnsembleDetector:
    """
    Weighted fusion of multiple detectors.

    Fusion: score = Σ(weight_i * score_i * confidence_i) / Σ(weight_i * confidence_i)

    Always reports limitations to the caller.
    Never uses the word "fake" — uses "likely_manipulated" or "highly_suspicious".
    """

    STANDARD_LIMITATIONS = [
        "Analysis is probabilistic, not definitive",
        "Advanced AI-generated content may evade detection",
        "Compression artifacts can produce false positives",
        "Results should be corroborated with other evidence",
    ]

    def __init__(self, detectors: Optional[List[BaseDetector]] = None, mock: bool = False):
        if mock or detectors is None:
            self._detectors = [MockDetector(0.15, 0.9)]
        else:
            self._detectors = detectors

    async def analyze(
        self,
        media_bytes: bytes,
        media_type: str = "image",
        known_bad_hashes: Optional[List[str]] = None,
    ) -> EnsembleResult:
        results: List[DetectorResult] = []
        for det in self._detectors:
            r = await det.analyze(media_bytes, media_type)
            results.append(r)

        # Weighted fusion
        total_weight = 0.0
        weighted_sum = 0.0
        for r, det in zip(results, self._detectors):
            if r.error:
                continue
            w = det.weight * r.confidence
            weighted_sum += w * r.score
            total_weight += w

        ensemble_score = weighted_sum / max(total_weight, 1e-9)
        label = _bucket_score(ensemble_score)

        # Confidence: average of individual confidences, penalised if detectors disagreed
        confidences = [r.confidence for r in results if not r.error]
        mean_conf = sum(confidences) / max(len(confidences), 1)
        scores_ok = [r.score for r in results if not r.error]
        disagreement = max(scores_ok) - min(scores_ok) if len(scores_ok) > 1 else 0
        ensemble_conf = mean_conf * (1 - 0.3 * disagreement)

        # Compute phash (from phash detector or fallback)
        phash = None
        for r in results:
            if r.detector in ("phash", "mock"):
                phash = r.evidence.get("phash")
                break

        return EnsembleResult(
            score=round(ensemble_score, 4),
            label=label,
            confidence=round(ensemble_conf, 4),
            limitations=self.STANDARD_LIMITATIONS.copy(),
            detector_results=results,
            phash=phash,
        )


# ── Default ensemble factory ──────────────────────────────────────────

def build_ensemble(mock: bool = False) -> EnsembleDetector:
    if mock:
        return EnsembleDetector(mock=True)
    return EnsembleDetector(detectors=[
        ELADetector(),
        PHashDetector(),
        MetadataDetector(),
        C2PADetector(),
    ])

