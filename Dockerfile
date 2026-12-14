# ============================================================
# Stage 1: Build Frontend Static Assets
# ============================================================
FROM node:22-alpine AS frontend-builder

WORKDIR /build/frontend

COPY frontend/package.json frontend/package-lock.json* ./
RUN npm install --no-audit --no-fund

COPY frontend/ ./
RUN npm run build

# ============================================================
# Stage 2: Lightweight Python Runtime (API + Plugins + SPA)
# ============================================================
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=3002 \
    STATIC_DIR=/app/static \
    CONFIG_PATH=/app/config/config.yaml \
    BACKUP_DIR=/app/backups \
    PLUGINS_DIR=/app/plugins

WORKDIR /app

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r ./backend/requirements.txt

COPY backend/ ./backend/
COPY config/config.example.yaml ./config/config.example.yaml
COPY plugins/examples/ ./plugins/examples/
COPY --from=frontend-builder /build/frontend/dist ./static/

RUN mkdir -p /app/backups /app/plugins /app/wallpapers \
    && useradd -m -u 1000 fnuser \
    && chown -R fnuser:fnuser /app

USER fnuser

EXPOSE 3002

CMD ["sh", "-c", "uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-3002} --proxy-headers"]
