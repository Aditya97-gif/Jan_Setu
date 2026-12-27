"""
Jan Setu · Celery Worker App
─────────────────────────────
Async task workers for all four modules with Celery beat schedule.
"""
from celery import Celery
from celery.schedules import crontab
import os

app = Celery(
    "jansetu",
    broker=os.environ.get("CELERY_BROKER_URL", "redis://redis:6379/1"),
    backend=os.environ.get("CELERY_RESULT_BACKEND", "redis://redis:6379/2"),
    include=[
        "apps.workers.tasks.policylens",
        "apps.workers.tasks.fixmycity",
        "apps.workers.tasks.servicebot",
        "apps.workers.tasks.truthshield",
    ],
)

app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_routes={
        "policylens.*": {"queue": "policylens"},
        "fixmycity.*": {"queue": "fixmycity"},
        "servicebot.*": {"queue": "servicebot"},
        "truthshield.*": {"queue": "truthshield"},
    },
    beat_schedule={
        "fixmycity-sla-check": {
            "task": "fixmycity.check_sla_escalations",
            "schedule": crontab(minute="*/5"),  # Every 5 minutes
        },
    },
)

if __name__ == "__main__":
    app.start()
