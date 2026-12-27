"""
Jan Setu · FastAPI Gateway
──────────────────────────
Central API gateway for all Jan Setu modules.
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.api.core.config import settings
from apps.api.core.db import engine, Base
from apps.api.core import errors  # Registers error handlers

# Import models & audit so SQLAlchemy's metadata knows about all tables
import apps.api.models  # noqa: F401
import apps.api.core.audit  # noqa: F401

from apps.api.routers import health, policylens, fixmycity, servicebot, truthshield
from apps.api.routers import auth as auth_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan: startup & shutdown hooks."""
    # Startup — create tables (dev only; use Alembic in prod)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown — dispose connection pool
    await engine.dispose()


app = FastAPI(
    title="Jan Setu API",
    description="Citizen-centric governance platform – API gateway",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# ── CORS ────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register exception handlers
errors.register_handlers(app)

# ── Routers ─────────────────────────────────────────────────────────
app.include_router(health.router)
app.include_router(auth_router.router)
app.include_router(policylens.router, prefix="/api/v1/policylens", tags=["PolicyLens"])
app.include_router(fixmycity.router, prefix="/api/v1/fixmycity", tags=["FixMyCity"])
app.include_router(servicebot.router, prefix="/api/v1/servicebot", tags=["ServiceBot"])
app.include_router(truthshield.router, prefix="/api/v1/truthshield", tags=["TruthShield"])


@app.get("/")
async def root():
    return {"app": "Jan Setu", "version": "0.1.0", "status": "running"}
