# ── Stage 1: Build deps ───────────────────────────────────────
FROM python:3.11-slim AS build
WORKDIR /app

# Install dependencies into a separate directory for clean copy
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ── Stage 2: Runtime ──────────────────────────────────────────
FROM python:3.11-slim AS runtime

# Principle of least privilege: non-root user
RUN groupadd -r appgroup && useradd -r -g appgroup -d /app -s /sbin/nologin appuser

WORKDIR /app

# Copy only installed packages from build stage
COPY --from=build /install /usr/local

# Copy application source
COPY --chown=appuser:appgroup . .

USER appuser

EXPOSE 8000

# Security-hardened uvicorn settings:
#   --no-access-log    — avoid logging request paths (may contain sensitive query params)
#   --workers 2        — multiple workers; adjust via WORKERS env var
ENV WORKERS=2

CMD ["sh", "-c", \
  "uvicorn main:app \
   --host 0.0.0.0 \
   --port 8000 \
   --workers ${WORKERS} \
   --no-access-log \
   --proxy-headers \
   --forwarded-allow-ips='*'"]
