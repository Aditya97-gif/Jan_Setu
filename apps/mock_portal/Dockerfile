FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl && rm -rf /var/lib/apt/lists/*

COPY apps/mock_portal/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY apps/mock_portal/ .

ENV FLASK_APP=app.py
ENV FLASK_ENV=development

EXPOSE 5050

CMD ["flask", "run", "--host=0.0.0.0", "--port=5050"]
