#!/usr/bin/env bash
set -euo pipefail

PREVIOUS_TAG="${1:-}"
if [ -z "${PREVIOUS_TAG}" ]; then
  echo "Usage: ./scripts/rollback_release.sh <previous_git_commit_or_tag>"
  exit 1
fi

echo "[1/3] Capturing pre-rollback database snapshot..."
./scripts/backup_postgres.sh || true

echo "[2/3] Checking out previous verified release tag: ${PREVIOUS_TAG}..."
git fetch --all
git checkout "${PREVIOUS_TAG}"

echo "[3/3] Rebuilding containers and verifying health..."
docker compose up -d --build
curl -fsS http://127.0.0.1:8000/health
echo "Rollback complete."
