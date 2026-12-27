"""
Jan Setu · Health Check Router
───────────────────────────────
Returns overall service health with individual checks for DB, Redis, MinIO.
"""
from __future__ import annotations

import redis.asyncio as aioredis
from fastapi import APIRouter
from minio import Minio
from sqlalchemy import text

from apps.api.core.config import settings
from apps.api.core.db import async_session

router = APIRouter(tags=["Health"])


async def _check_db() -> dict:
    """Verify PostgreSQL connectivity."""
    try:
        async with async_session() as session:
            await session.execute(text("SELECT 1"))
        return {"status": "healthy"}
    except Exception as exc:
        return {"status": "unhealthy", "error": str(exc)}


async def _check_redis() -> dict:
    """Verify Redis connectivity."""
    try:
        r = aioredis.from_url(settings.REDIS_URL)
        await r.ping()
        await r.aclose()
        return {"status": "healthy"}
    except Exception as exc:
        return {"status": "unhealthy", "error": str(exc)}


def _check_minio() -> dict:
    """Verify MinIO connectivity."""
    try:
        client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
        )
        client.list_buckets()
        return {"status": "healthy"}
    except Exception as exc:
        return {"status": "unhealthy", "error": str(exc)}


@router.get("/health")
async def health_check():
    """Aggregate health check for all backing services."""
    db = await _check_db()
    redis_status = await _check_redis()
    minio_status = _check_minio()

    overall = "healthy"
    for svc in (db, redis_status, minio_status):
        if svc["status"] != "healthy":
            overall = "degraded"
            break

    return {
        "app": "Jan Setu",
        "status": overall,
        "services": {
            "database": db,
            "redis": redis_status,
            "minio": minio_status,
        },
    }
