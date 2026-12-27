"""
Jan Setu · Celery Tasks — FixMyCity
──────────────────────────────────────
"""
import asyncio
import logging
from apps.workers.celery_app import app

logger = logging.getLogger(__name__)


@app.task(name="fixmycity.process_report", bind=True, max_retries=3,
          default_retry_delay=5, queue="fixmycity")
def process_report(self, report_id: str, lat: float, lon: float,
                   description: str = "", category: str = None,
                   language: str = "en", reporter_id: str = None,
                   image_path: str = None):
    """Process a civic report: classify → severity → route → notify."""
    import sys
    sys.path.insert(0, "/app")
    try:
        from packages.fixmycity.pipeline import process_report as _process

        image_bytes = None
        if image_path:
            try:
                with open(image_path, "rb") as f:
                    image_bytes = f.read()
            except Exception:
                pass

        async def _run():
            return await _process(
                report_id=report_id, lat=lat, lon=lon,
                description=description, category=category,
                image_bytes=image_bytes, lang=language,
                reporter_id=reporter_id,
            )

        result = asyncio.run(_run())
        logger.info("FixMyCity report processed: %s severity=%s", report_id, result.get("severity"))
        return result
    except Exception as exc:
        logger.error("FixMyCity task error: %s", exc)
        raise self.retry(exc=exc)


@app.task(name="fixmycity.check_sla_escalations", queue="fixmycity")
def check_sla_escalations():
    """Periodic SLA check — escalate overdue tickets."""
    import sys
    sys.path.insert(0, "/app")
    from packages.fixmycity.pipeline import check_sla_escalations as _check

    async def _run():
        return await _check(db_session=None)

    return asyncio.run(_run())
