# RKS AI Automation OS (v1.0)
**RKS Global AI Consulting Pvt. Ltd.** — *One Company. One Platform. One AI Workforce.*

Production-grade Autonomous Company Operating System powered by **100 specialized AI agents**, **10 business departments**, **10 configurable human supervisory seats (`H01`–`H10`)**, central **AI CEO (`MGT-001`)** on LangGraph, **FastAPI** control plane, **Next.js 16** 25-module Command Center (including Module 25 `ADM`: Admin, HR & Corporate Affairs), **PostgreSQL + `pgvector`**, **Redis**, **n8n (`WF01`–`WF15`)**, and backend-enforced **INR 50,000** monthly hard budget & Human-in-the-Loop (HITL) governance.

## Quick Start (Local Development)
```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r backend\requirements.txt
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe -m scripts.seed_db
.\.venv\Scripts\uvicorn.exe backend.main:app --host 127.0.0.1 --port 8000
```
Frontend:
```powershell
cmd /c "cd frontend && npm.cmd install && npm.cmd run dev"
```

## Key Documentation
- [User & Operator Training Guide](docs/TRAINING_GUIDE.md)
- [Final Master Document](docs/FINAL_MASTER_DOCUMENT.md)
- [Final Engineering Acceptance Report](docs/FINAL_ENGINEERING_ACCEPTANCE_REPORT.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Deployment Guide](docs/DEPLOYMENT_GUIDE.md)
- [Test Report](docs/TEST_REPORT.md)
