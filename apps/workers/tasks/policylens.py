"""
Jan Setu · Celery Tasks — PolicyLens
──────────────────────────────────────
"""
import asyncio
import logging
from apps.workers.celery_app import app

logger = logging.getLogger(__name__)


@app.task(name="policylens.process_document", bind=True, max_retries=3,
          default_retry_delay=10, queue="policylens")
def process_document(self, doc_id: str, text: str = "", language: str = "en",
                     doc_type: str = "scheme", file_path: str = None):
    """Process a document: ingest → chunk → extract structured data."""
    import sys
    sys.path.insert(0, "/app")
    try:
        from packages.policylens.pipeline import ingest_text, extract_structured

        async def _run():
            ingested = ingest_text(text or "", {"doc_type": doc_type, "language": language})
            structured = await extract_structured(doc_id, ingested["chunks"], doc_type, language)
            return {"doc_id": doc_id, "chunks": len(ingested["chunks"]), "extraction": structured}

        result = asyncio.run(_run())
        logger.info("PolicyLens document processed: %s", doc_id)
        return result
    except Exception as exc:
        logger.error("PolicyLens task error: %s", exc)
        raise self.retry(exc=exc)


@app.task(name="policylens.generate_audio", bind=True, max_retries=2, queue="policylens")
def generate_audio_task(self, explainer_id: str, text: str, lang: str = "hi"):
    """Generate TTS audio for an explainer."""
    import sys
    sys.path.insert(0, "/app")
    try:
        from packages.policylens.pipeline import generate_audio

        async def _run():
            return await generate_audio(text, lang)

        return asyncio.run(_run())
    except Exception as exc:
        raise self.retry(exc=exc)
