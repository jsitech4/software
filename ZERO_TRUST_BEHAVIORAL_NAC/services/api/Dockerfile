FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN useradd --create-home --uid 10001 app
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./alembic.ini
RUN mkdir -p /app/model-artifacts && chown -R app:app /app/model-artifacts
USER app
EXPOSE 8000
# Uvicorn's default access log includes request query strings. OIDC callback URLs
# carry short-lived authorization codes, so use application audit events rather
# than raw HTTP access logs for this browser-facing API container.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000 --no-access-log"]

