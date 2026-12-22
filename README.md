# RKS AI Automation OS (v1.0)
**RKS Global AI Consulting Pvt. Ltd.** — *One Company. One Platform. One AI Workforce.*

Production-grade Autonomous Company Operating System powered by **100 registered specialized AI agents**, **10 business departments**, **10 configurable human supervisory seats (`H01`–`H10`)**, central **AI CEO (`MGT-001`)** on LangGraph + 16-state Mission Lifecycle & 4-Layer Company Memory, **FastAPI** control plane (`101` OpenAPI paths), **Next.js 16** 25-module Command Center (plus Training Academy), **PostgreSQL + `pgvector`** (`64` ORM tables), **Redis**, **n8n (`WF01`–`WF15`)**, and backend-enforced **INR 50,000** monthly hard budget & Human-in-the-Loop (HITL) governance.

## Quick Start (Windows Local + Optional Virtual URL)
```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r backend\requirements.txt
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe -m scripts.seed_db
cmd /c "cd frontend && npm.cmd install && npm.cmd run build"
.\scripts\start_local_rks.ps1
```
Open `http://127.0.0.1:3000` (proxies `/api/v1/*` and `/health` dynamically at runtime to backend `:8000`).

## Canonical Documentation (`docs/`)
- [Project Status](docs/PROJECT_STATUS.md) • [Production Readiness Report](docs/PRODUCTION_READINESS_REPORT.md) • [Release Notes](docs/RELEASE_NOTES.md)
- [Architecture](docs/ARCHITECTURE.md) • [Agent Registry (100)](docs/AGENT_REGISTRY.md) • [Department & Seat Structure](docs/DEPARTMENT_STRUCTURE.md)
- [Command Center Module Inventory (25 + Training)](docs/MODULE_INVENTORY.md) • [API Documentation](docs/API_DOCUMENTATION.md) • [Database Design (64 Tables)](docs/DATABASE_DESIGN.md)
- [Security & RBAC](docs/SECURITY_AND_RBAC.md) • [Testing & QA Report](docs/TESTING_AND_QA_REPORT.md) • [Integration Status](docs/INTEGRATION_STATUS.md)
- [Deployment Guide](docs/DEPLOYMENT_GUIDE.md) • [Environment Configuration](docs/ENVIRONMENT_CONFIGURATION.md) • [Backup & Disaster Recovery](docs/BACKUP_AND_DISASTER_RECOVERY.md)
- [Repository Cleanup Report](docs/REPOSITORY_CLEANUP_REPORT.md) • [Next-Phase Deployment Plan](docs/NEXT_PHASE_DEPLOYMENT_PLAN.md) • [Official Training Manual](docs/TRAINING_GUIDE.md)

*(Historical design/audit documents preserved cleanly in `docs/archive/`.)*
