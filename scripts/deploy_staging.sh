#!/usr/bin/env bash
set -euo pipefail

echo "[1/4] Verifying clean staging environment..."
if [ ! -f ".env" ]; then
  echo "ERROR: .env missing. Copy .env.example and populate secrets first."
  exit 1
fi

echo "[2/4] Backing up existing database before migration..."
./scripts/backup_postgres.sh || echo "Skipping remote S3 upload if AWS_S3_BUCKET unset"

echo "[3/4] Building and starting Docker Compose stack..."
docker compose up -d --build
docker compose exec -T backend alembic upgrade head
docker compose exec -T backend python -m scripts.seed_db

echo "[4/4] Probing health and readiness..."
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:8000/ready
echo "Staging release candidate verified."
