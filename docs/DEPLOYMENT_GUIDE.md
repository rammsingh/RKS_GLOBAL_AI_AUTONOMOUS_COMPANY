# Deployment & Recovery Guide — RKS AI Automation OS

**Production Deployment Rule:** Do **not** deploy to production or alter existing AWS `t3.micro` / n8n / PostgreSQL systems without explicit Founder authorization.

## 1. Local Development Runbook (Windows)
1. Activate Python `.venv` and apply Alembic migrations:
   ```powershell
   .\.venv\Scripts\alembic.exe upgrade head
   .\.venv\Scripts\python.exe -m scripts.seed_db
   ```
2. Start FastAPI Control Plane (`http://127.0.0.1:8000`):
   ```powershell
   .\.venv\Scripts\uvicorn.exe backend.main:app --host 127.0.0.1 --port 8000
   ```
3. Start Next.js Command Center (`http://127.0.0.1:3000`):
   ```powershell
   cmd /c "cd frontend && npm.cmd run dev"
   ```

## 2. Production AWS EC2 (`t3.medium` / `t3.large`) Docker Deployment
1. Keep existing `t3.micro` n8n node isolated and untouched.
2. Provision a dedicated EC2 host (`t3.medium` 4 GiB RAM minimum; `t3.large` 8 GiB recommended) with Docker & Docker Compose.
3. Configure `.env` from `.env.example` using AWS Secrets Manager values (strong `JWT_SECRET_KEY`, `CSRF_SECRET_KEY`, PostgreSQL password, and only authorized provider/integration tokens).
4. Launch the full stack (`PostgreSQL + pgvector`, `Redis 7`, `FastAPI`, `Next.js`, `Prometheus`, `Grafana`):
   ```bash
   docker compose up -d --build
   docker compose exec backend alembic upgrade head
   docker compose exec backend python -m scripts.seed_db
   ```
5. Configure Nginx reverse proxy (`infrastructure/aws/nginx.conf`) with Certbot/ACM TLS (`HTTPS`), HSTS, and security headers.

## 3. Backups & Rollback
- **Automated Daily Backup:** Run `scripts/backup_postgres.sh` via cron to create gzipped `pg_dump` + SHA-256 checksums uploaded with `AES256` encryption to AWS S3.
- **Application Rollback:** Pin container image tags per release; roll back Alembic migrations with `alembic downgrade -1` only after verified S3 database backup.
