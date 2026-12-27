# ── Build stage ───────────────────────────────────────────────────────
FROM python:3.11-slim AS base

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY apps/api/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code, tests, evals & migrations
COPY apps/ ./apps/
COPY packages/ ./packages/
COPY data/ ./data/
COPY scripts/ ./scripts/
COPY tests/ ./tests/
COPY evals/ ./evals/
COPY alembic.ini ./alembic.ini
COPY alembic/ ./alembic/
COPY pytest.ini ./pytest.ini

ENV PYTHONPATH=/app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

CMD ["uvicorn", "apps.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
