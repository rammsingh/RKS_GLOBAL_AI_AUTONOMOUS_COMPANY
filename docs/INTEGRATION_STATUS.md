# Integration Status Matrix — RKS AI Automation OS

**Policy:** Every external service is classified strictly across implementation, configuration, connectivity, and test evidence. No live credentials or external dispatches were fabricated during QA.

| Integration | Adapter / Module | Implemented | Configured Locally | Connected Live | Verification State | Next Requirement |
| :--- | :--- | :---: | :---: | :---: | :--- | :--- |
| **PostgreSQL + pgvector** | `backend/core/database.py`, `migrations/` (`64` ORM tables) | Yes | SQLite WAL active; PG via `.env` | Pending Staging PG | Disposable Alembic `upgrade/downgrade/upgrade` + `seed_db` **PASSED** | AWS RDS/Docker `pgvector:pg16` |
| **Redis 7 Queue** | `backend/orchestration/scheduler.py` (`RedisQueueClient`) | Yes | Unset (DB fallback active) | Pending `REDIS_URL` | DB queue fallback **PASSED** | Docker Compose `redis:7-alpine` |
| **LangGraph + AI CEO** | `backend/orchestration/ai_ceo.py`, `mission_engine.py` | Yes | Yes | In-process | Multi-agent planning & TAO **PASSED** | Live LLM key optional |
| **Gemini / OpenAI / DeepSeek** | `backend/routing/model_router.py` | Yes | Unconfigured (`""`) | **No** (Deterministic fallback) | Deterministic router, retry, budget lock **PASSED**; external API **Awaiting Credentials** | Add API keys to `.env` / Secrets Mgr |
| **Ollama Local Models** | `backend/routing/model_router.py` | Yes | Unconfigured (`""`) | **No** | Adapter present; dev host has `7.68 GB` RAM (`Not recommended locally`) | `>= 8 GB` host if needed |
| **Self-Hosted n8n (`WF01–WF15`)** | `backend/integrations/n8n_adapter.py` | Yes | Unconfigured (`""`) | **No** | HMAC signing & unconfigured guard **PASSED**; **Awaiting Credentials** | `N8N_BASE_URL`, `N8N_API_KEY`, `N8N_WEBHOOK_SECRET` |
| **RKS AI Media Studio 2.0** | `backend/integrations/media_studio_adapter.py` | Yes | Base URL set | **Standby** | REST adapter preserved (sibling repo untouched) | Start Media Studio on separate port |
| **Email / SMTP (SES)** | `backend/integrations/adapters.py` | Yes | Unconfigured | **No** | **Awaiting Credentials** (`unconfigured` reported honestly) | `SMTP_HOST`, `SMTP_USERNAME`, `SMTP_PASSWORD` |
| **WhatsApp Business API** | `backend/integrations/adapters.py`, `admin_hr.py` | Yes | Unconfigured | **No** | HITL EN/HI drafting **PASSED**; outbound **Awaiting Credentials** | `WHATSAPP_*` Meta Cloud API creds |
| **AWS S3 / Secrets Mgr / CloudWatch** | `scripts/backup_postgres.sh`, `config.py` | Yes | `ap-south-1` default | **No** | **Awaiting Credentials** & staging EC2 IAM role | `AWS_S3_BUCKET`, IAM instance profile |
| **Prometheus + Grafana** | `backend/main.py` (`/metrics`), `prometheus.yml` | Yes | Yes | Local `/metrics` **PASSED** | Live Prometheus text exposition verified `200 OK` | Docker Compose Grafana provisioning |
| **OpenTelemetry** | `backend/requirements.txt` (`opentelemetry-api/sdk`) | Dependency pinned | No | **No** | **Not Required for Initial POC** (`structlog` + Prometheus active) | Wire OTLP exporter in staging phase |
| **Google Workspace / LinkedIn / IG / GitHub API / Calendly / Payments** | `backend/integrations/adapters.py` | Adapter flags | Unconfigured | **No** | **Awaiting Credentials** (Calendly & Payment gateway **Not Required for Initial POC**) | OAuth/PATs prior to live automation |
