FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl libpq-dev gcc && rm -rf /var/lib/apt/lists/*

COPY apps/api/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt celery[redis]==5.4.0

COPY apps/ ./apps/
COPY packages/ ./packages/
COPY data/ ./data/

ENV PYTHONPATH=/app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

CMD ["celery", "-A", "apps.workers.celery_app", "worker", \
     "--loglevel=info", "-Q", "celery,policylens,fixmycity,servicebot,truthshield", "-c", "4"]
