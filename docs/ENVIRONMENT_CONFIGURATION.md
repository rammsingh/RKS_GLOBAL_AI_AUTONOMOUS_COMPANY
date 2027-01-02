# Environment Configuration — RKS AI Automation OS

**Source Templates:** [.env.example](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/.env.example) • [.env.staging.poc.example](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/.env.staging.poc.example) • **Config Loader:** [config.py](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/backend/core/config.py)  
Never commit `.env`, `.pem`, `.key`, credentials, or SQLite files to Git.

---

## 1. Environment Variable Reference

| Variable | Default / Dev Value | Production / Staging Requirement |
| :--- | :--- | :--- |
| `APP_NAME` | `"RKS Autonomous Company 1.0"` | Display/health service identifier |
| `APP_ENV` | `development` | Set `production` on AWS EC2; triggers strict secret-length startup validation |
| `TENANT_ID` | `rks-global-internal` | Logical tenant boundary |
| `API_HOST` / `API_PORT` | `127.0.0.1` / `8000` | `0.0.0.0` inside Docker container |
| `FRONTEND_URL` / `CORS_ORIGINS` | `http://127.0.0.1:3000,http://localhost:3000` | Set to exact production/staging HTTPS origin |
| `JWT_SECRET_KEY` | dev placeholder *(rejected in prod)* | Random `>= 32` chars from AWS Secrets Manager |
| `CSRF_SECRET_KEY` | dev placeholder *(rejected in prod)* | Random `>= 24` chars from AWS Secrets Manager |
| `ACCESS_TOKEN_EXPIRE_MINUTES` / `REFRESH_TOKEN_EXPIRE_DAYS` | `480` / `7` | Session TTL policy (`5..1440` min enforced) |
| `DATABASE_URL` | `sqlite+aiosqlite:///./rks_autonomous_dev.db` | Staging/Prod: `postgresql+asyncpg://<user>:<pass>@postgres:5432/rks_autonomous` |
| `SYNC_DATABASE_URL` | `sqlite:///./rks_autonomous_dev.db` | Staging/Prod: `postgresql+psycopg://<user>:<pass>@postgres:5432/rks_autonomous` |
| `REDIS_URL` | `""` *(DB queue fallback active)* | Staging/Prod: `redis://redis:6379/0` |
| `WORKER_CONCURRENCY` | `5` | Strictly bounded `1..25` in Pydantic `Settings` |
| `POC_ALLOWLIST_ENABLED` / `POC_ALLOWED_AGENTS` / `POC_ENABLE_SUPPORT_ROUTING` | `false` / `MGT-001,SAL-002,SAL-006,SAL-011,FIN-002` / `false` | Set `POC_ALLOWLIST_ENABLED=true` in AWS Staging POC to run the minimum closed-loop agents (add `SUP-002` only when `POC_ENABLE_SUPPORT_ROUTING=true`) and pause all remaining agents |
| `MONTHLY_BUDGET_HARD_LIMIT_INR` / `MONTHLY_AI_API_LIMIT_INR` | `50000` / `20000` | Configurable via ENV/Secrets; sub-thresholds scale proportionally if omitted; set `BUDGET_ALLOW_LIMIT_OVERRIDE=true` to exceed `50000` |
| `BUDGET_HARD_FREEZE_ENABLED` | `true` | `true` enforces atomic hard block; set `false` in AWS Staging POC for spend alerts + H01 `/api/v1/system/emergency-stop` kill-switch control instead of an unchangeable hard freeze |
| `GEMINI_API_KEY`, `OPENAI_API_KEY`, `DEEPSEEK_API_KEY` | `""` *(unconfigured = deterministic fallback)* | Required only when activating live paid LLM calls |
| `OLLAMA_BASE_URL` | `""` *(disabled on 7.68 GB dev host)* | Optional self-hosted Ollama URL on `>= 8 GB` host |
| `N8N_BASE_URL`, `N8N_API_KEY`, `N8N_WEBHOOK_SECRET` | `""` | Existing self-hosted n8n webhook authentication |
| `RKS_MEDIA_STUDIO_BASE_URL` | `http://127.0.0.1:8000` | Point to separate port when RKS AI Media Studio 2.0 runs alongside Command Center |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL` | `""` / `587` | Outbound email provider credentials |
| `WHATSAPP_API_URL`, `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID` | `""` | Official Meta WhatsApp Cloud API credentials |
| `AWS_REGION`, `AWS_S3_BUCKET`, `AWS_SECRETS_MANAGER_PREFIX` | `ap-south-1`, `""`, `rks-autonomous/` | Encrypted DB/doc backup bucket & Secrets Manager prefix |
| `NEXT_PUBLIC_API_URL` *(frontend)* | `""` *(browser uses same-origin `/api/v1/*` proxy)* | Leave empty when serving through Next.js rewrite or Nginx reverse proxy |
| `BACKEND_INTERNAL_URL` *(frontend server)* | `http://127.0.0.1:8000` (`http://backend:8000` in Docker) | Internal URL used by Next.js server `rewrites()` |
