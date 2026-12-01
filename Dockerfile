# Stage 1: Build React 19 + TypeScript Vite bundle
FROM node:22.11-alpine3.20 AS frontend-builder
WORKDIR /build
COPY frontend/package*.json ./frontend/
COPY locales ./locales
WORKDIR /build/frontend
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# Stage 2: Minimal unprivileged Python 3.12 runtime
FROM python:3.12.7-slim-bookworm AS runtime
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

ARG USER_ID=1000
ARG GROUP_ID=1000

RUN apt-get -o Acquire::ForceIPv4=true -o Acquire::http::Timeout=15 -o Acquire::Retries=3 update \
    && apt-get -o Acquire::ForceIPv4=true -o Acquire::http::Timeout=15 -o Acquire::Retries=3 install -y --no-install-recommends \
    ca-certificates \
    curl \
    fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid ${GROUP_ID} appgroup \
    && useradd --uid ${USER_ID} --gid appgroup --create-home appuser

COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir --default-timeout=60 .

COPY locales ./locales
COPY config ./config
COPY data ./data
COPY --from=frontend-builder /build/frontend/dist ./frontend/dist

RUN mkdir -p /app/storage && chown -R appuser:appgroup /app

ARG APP_VERSION=0.1.0
LABEL org.opencontainers.image.title="FinTech Solutions USA Platform" \
      org.opencontainers.image.description="Autonomous US Financial Analytics, Tax Compliance (LLC/S-Corp/C-Corp, Wayfair Nexus) & Gemini 4 Neon CFO Audit" \
      org.opencontainers.image.version="${APP_VERSION}" \
      org.opencontainers.image.authors="Igor Kramarenko <googyaipro@gmail.com>" \
      org.opencontainers.image.source="https://github.com/googyaipro"

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD curl --fail --silent http://127.0.0.1:8000/health || exit 1

CMD ["uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
