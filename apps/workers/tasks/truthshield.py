"""
Jan Setu · Celery Tasks — TruthShield
──────────────────────────────────────
"""
import asyncio
import logging
from apps.workers.celery_app import app

logger = logging.getLogger(__name__)


@app.task(name="truthshield.process_claim", bind=True, max_retries=2,
          queue="truthshield")
def process_claim(self, text: str, source_url: str = None, cluster_id: str = None):
    """Full TruthShield text pipeline: extract → evidence → verdict."""
    import sys
    sys.path.insert(0, "/app")
    try:
        from packages.truthshield.claim_pipeline import process_text

        async def _run():
            return await process_text(text, source_url=source_url)

        result = asyncio.run(_run())
        logger.info("TruthShield claim processed: %d verdicts", result.get("claims_found", 0))
        return result
    except Exception as exc:
        logger.error("TruthShield claim error: %s", exc)
        raise self.retry(exc=exc)


@app.task(name="truthshield.process_media", bind=True, max_retries=2,
          queue="truthshield")
def process_media(self, media_path: str, media_type: str = "image", mock: bool = True):
    """Media forensics pipeline: ELA + phash + metadata + ensemble verdict."""
    import sys
    sys.path.insert(0, "/app")
    try:
        from packages.truthshield.media_forensics import build_ensemble

        with open(media_path, "rb") as f:
            media_bytes = f.read()

        ensemble = build_ensemble(mock=mock)

        async def _run():
            return await ensemble.analyze(media_bytes, media_type=media_type)

        result = asyncio.run(_run())
        return result.to_dict()
    except Exception as exc:
        logger.error("TruthShield media error: %s", exc)
        raise self.retry(exc=exc)
