# Deployment Guide — RKS AI Automation OS

**Policy:** Do **not** alter existing production AWS `t3.micro` / n8n / databases without explicit Founder authorization.

---

## 1. Local Development & Team Virtual-URL Runbook (Windows)
1. One-time environment setup:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\pip.exe install -r backend\requirements.txt
   .\.venv\Scripts\alembic.exe upgrade head
   .\.venv\Scripts\python.exe -m scripts.seed_db
   cmd /c "cd frontend && npm.cmd install && npm.cmd run build"
   ```
2. Launch Backend (`:8000`) + Next.js Standalone (`0.0.0.0:3000`, runtime `/api/v1/*` proxy included):
   ```powershell
   .\scripts\start_local_rks.ps1
   ```
3. Access locally at `http://127.0.0.1:3000` (or share on office Wi-Fi via host IP `:3000` / via HTTPS tunnel such as `cloudflared tunnel --url http://127.0.0.1:3000` or `ssh -R 80:127.0.0.1:3000 a.pinggy.io` with strong passwords configured).

---

## 2. Docker Compose Staging / AWS EC2 (`t3.medium` / `t3.large`)
1. Copy `.env.example` to `.env`, set `APP_ENV=production`, strong `JWT_SECRET_KEY` (>=32 chars), `CSRF_SECRET_KEY` (>=24 chars), PostgreSQL credentials, and authorized provider keys.
2. Verify [docker-compose.yml](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/docker-compose.yml) routes `frontend` API calls dynamically via `BACKEND_INTERNAL_URL=http://backend:8000` (with `NEXT_PUBLIC_API_URL` empty for same-origin proxy).
3. Run staging deployment ([deploy_staging.sh](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/scripts/deploy_staging.sh)):
   ```bash
   ./scripts/deploy_staging.sh
   ```
   (Backs up DB → builds/starts PostgreSQL `pgvector:pg16`, Redis 7, FastAPI, Next.js, Prometheus, Grafana → runs `alembic upgrade head` → `python -m scripts.seed_db` → probes `/health` & `/ready`.)
4. Place [nginx.conf](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/infrastructure/aws/nginx.conf) in front for TLS (`HTTPS`), HSTS, and security headers.
