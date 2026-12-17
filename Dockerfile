FROM python:3.12-slim AS builder
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt \
 && find /install -type d -name "__pycache__" -exec rm -rf {} +

FROM python:3.12-slim AS runtime
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

RUN apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && apt-get install -y --no-install-recommends passwd login \
 && apt-get clean \
 && rm -rf /var/lib/apt/lists/* /var/cache/apt/archives/* /tmp/* \
 && (python -m pip uninstall -y pip setuptools wheel 2>/dev/null || true) \
 && groupadd -r appgroup \
 && useradd -r -g appgroup -u 1000 appuser

COPY --from=builder /install /usr/local
COPY --chown=appuser:appgroup app ./app
USER appuser
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s CMD python -c \
  "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8080\")}/healthz')"

CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
