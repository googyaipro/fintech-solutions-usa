#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

VERSION="$(tr -d '[:space:]' < "${ROOT_DIR}/VERSION")"
DOCKER_REPO="${DOCKER_REPO:-igninum/fintech-solutions-usa}"
PLATFORM="${DOCKER_PLATFORM:-linux/amd64}"
PUSH_IMAGE="false"

for arg in "$@"; do
  case "${arg}" in
    --push)
      PUSH_IMAGE="true"
      ;;
    --verify-only)
      PUSH_IMAGE="false"
      ;;
    *)
      echo "Unknown option: ${arg}" >&2
      echo "Usage: $0 [--verify-only | --push]" >&2
      exit 2
      ;;
  esac
done

echo "==> [1/5] Running i18n, security, and pytest pre-flight checks..."
.venv/bin/python scripts/validate_i18n.py
.venv/bin/python scripts/security_check.py \
  src/ frontend/ tests/ locales/ \
  Dockerfile docker-compose.yml docker-compose.prod.yml .dockerignore .env.example \
  README.md README_RU.md README_HE.md CHANGELOG.md \
  scripts/docker_publish.sh scripts/update_dockerhub_overview.py
.venv/bin/pytest -q tests/
docker compose -f docker-compose.prod.yml config --quiet

echo "==> [2/5] Building Docker image (${DOCKER_REPO}:${VERSION}, :latest) for ${PLATFORM}..."
docker buildx build \
  --platform "${PLATFORM}" \
  --network=host \
  --build-arg "APP_VERSION=${VERSION}" \
  -t "${DOCKER_REPO}:${VERSION}" \
  -t "${DOCKER_REPO}:latest" \
  --load \
  .

echo "==> [3/5] Verifying non-root execution & zero secrets in image layers..."
RUNTIME_UID="$(docker run --rm --entrypoint id "${DOCKER_REPO}:${VERSION}" -u)"
if [[ "${RUNTIME_UID}" == "0" ]]; then
  echo "ERROR: Container runs as root (uid=0)!" >&2
  exit 1
fi
echo "Confirmed unprivileged UID=${RUNTIME_UID}"

docker run --rm --entrypoint sh "${DOCKER_REPO}:${VERSION}" -c \
  'if [ -e /app/.env ] || [ -e /app/storage/fintech_solutions_usa.sqlite3 ] || [ -e /app/storage/fintech_solutions.sqlite3 ]; then echo "SECRET_LEAK"; exit 1; fi'
echo "Confirmed zero .env or runtime SQLite DB inside image"

docker run --rm --entrypoint python3 "${DOCKER_REPO}:${VERSION}" -c \
  'import importlib.util; assert importlib.util.find_spec("numpy") is None, "numpy/X86_V2 forbidden in runtime image"'
echo "Confirmed zero numpy/X86_V2 binary dependency inside image"

echo "==> [4/5] Running live container boot & endpoint smoke test..."
SMOKE_NAME="fintech_usa_hub_smoke_$$"
cleanup_smoke() {
  docker rm -f "${SMOKE_NAME}" >/dev/null 2>&1 || true
}
trap cleanup_smoke EXIT

docker run -d --name "${SMOKE_NAME}" \
  -p 127.0.0.1:18089:8000 \
  -e SQLITE_DB_PATH=/tmp/smoke_fintech_usa.sqlite3 \
  -e FINTECH_API_KEY=smoke-test-api-key-not-production \
  "${DOCKER_REPO}:${VERSION}" >/dev/null

for attempt in $(seq 1 20); do
  if curl -fsS http://127.0.0.1:18089/health >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

curl -fsS http://127.0.0.1:18089/health
echo ""
curl -fsS http://127.0.0.1:18089/api/v1/auth/me
echo ""

if [[ "${PUSH_IMAGE}" == "true" ]]; then
  echo "==> [5/5] Pushing ${DOCKER_REPO}:${VERSION} and ${DOCKER_REPO}:latest to Docker Hub..."
  docker push "${DOCKER_REPO}:${VERSION}"
  docker push "${DOCKER_REPO}:latest"
  .venv/bin/python scripts/update_dockerhub_overview.py
  echo "Published ${DOCKER_REPO}:${VERSION} and ${DOCKER_REPO}:latest with updated Repository Overview."
else
  echo "==> [5/5] Verification passed (--verify-only). Run with --push to publish to Docker Hub."
fi
