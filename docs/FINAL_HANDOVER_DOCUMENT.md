# Final Operational Handover Document — RKS AI Automation OS (v1.0)

**Company:** RKS Global AI Consulting Pvt. Ltd.  
**Founder & CEO:** Ramakant Singh  
**Handover Date:** 2026-12-16

---

## 1. Repository & Runtime Overview
- **Core Repository:** `c:\Projects\Github\RKS_GLOBAL_AI_AUTONOMOUS_COMPANY`
- **Independent Sibling Application (Preserved):** `c:\Projects\Github\RKS_AI_Media_Studio-` (integrated via REST APIs only)
- **Excluded Projects (Untouched):** `Real Estate AI Agent-2`, `TelegramView`, `Telegram`
- **Backend Entrypoint:** `backend.main:app` (FastAPI + LangGraph + SQLAlchemy 2.x + Alembic)
- **Frontend Entrypoint:** `frontend/` (Next.js `16.5.2` + TypeScript + Tailwind CSS, 25 modules incl. Module 25 `ADM`)

## 2. Day-1 Operational Procedure (Staging / Authorized Production)
1. Copy `.env.example` to `.env` and populate production secrets (`JWT_SECRET_KEY`, `CSRF_SECRET_KEY`, `DATABASE_URL`, `REDIS_URL`, and only authorized AI/channel API keys).
2. Run `docker compose up -d --build` (or `./scripts/deploy_staging.sh`).
3. Verify `GET /health`, `GET /ready`, and `GET /metrics`.
4. Open `http://127.0.0.1:3000` (or `https://command.rksglobalai.com`) and complete one-time **Bootstrap Founder (`H01`)**.
5. Onboard actual team members and map them to supervisory seats `H01`–`H10`.
6. Execute the first live **Sales-to-Quotation** pipeline (`Lead Discovery → Proposal → Quotation → HITL Approval → Outreach`).

## 3. Post-Launch Operating Mode Responsibilities
Once launched, autonomous operations and engineering maintenance follow strict guardrails:
- Monitor `/health`, `/metrics` (Prometheus + Grafana), queue depth, and `incidents`.
- Track monthly spend against `₹25k` / `₹35k` / `₹42.5k` / `₹50k` thresholds in **22. Cost & Usage**.
- Review daily executive digests (`GET /api/v1/reports/executive-digest`).
- Never modify approved permissions, budget ceilings, legal entity status (OPC), or production schemas without explicit Founder authorization.
