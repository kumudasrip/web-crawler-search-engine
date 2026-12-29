FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY backend/requirements.txt backend/requirements-redis.txt /app/backend/
RUN pip install --no-cache-dir -r backend/requirements.txt -r backend/requirements-redis.txt

COPY alembic.ini /app/alembic.ini
RUN useradd --create-home --uid 10001 appuser
COPY --chown=appuser:appuser backend /app/backend

USER appuser

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && uvicorn backend.app.main:app --host 0.0.0.0 --port 8000"]
