# Next-Phase Deployment, Staging & POC Execution Plan

---

## Phase 1: GitHub Release Approval (Founder Sign-Off)
1. Review local closure commit diff (`git log` / `git diff checkpoint-pre-closure-52268c0..HEAD`).
2. Approve pushing `main` cleanly to `origin/main` (never force-push).

## Phase 2: AWS Staging Deployment (`t3.large` Recommended; Keep Legacy `t3.micro` Untouched)
1. Provision a dedicated AWS EC2 staging host (`t3.large`, 8 GiB RAM, Ubuntu 24.04) in `ap-south-1`, leaving existing `t3.micro` and existing production n8n/DB untouched.
2. Configure `.env` from `.env.example` backed by AWS Secrets Manager (`APP_ENV=production`, strong `JWT_SECRET_KEY`/`CSRF_SECRET_KEY`, `CORS_ORIGINS`, S3 bucket).
3. Deploy Docker Compose stack (`PostgreSQL 16 + pgvector`, `Redis 7`, `FastAPI`, `Next.js 16`, `Prometheus`, `Grafana`) behind Nginx TLS (`nginx.conf`):
   ```bash
   ./scripts/deploy_staging.sh
   ```
4. Configure staging `GEMINI_API_KEY` + authorized sandbox SMTP/WhatsApp/n8n webhook keys and run headless Playwright E2E + live LLM budget-cap smoke test (`<= INR 2,500/day`).

## Phase 3: AWS Staging Minimum-Agent Closed-Loop POC (ENV/Secrets Configured)
Start live staging operations with **only the minimum closed-loop agents** (no fixed 50-agent requirement; use [.env.staging.poc.example](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/.env.staging.poc.example) with `POC_ALLOWLIST_ENABLED=true`):
1. `MGT-001` — AI CEO Mission Orchestrator *(decomposes target accounts & closed-loop objectives)*
2. `SAL-002` — Lead Discovery Agent *(targeted India/UAE/US ICP discovery & registration)*
3. `SAL-006` — Lead Qualification Agent *(ICP research & qualification scoring)*
4. `SAL-011` — Proposal & Quotation Agent *(generates draft proposals & `%PDF-1.4` quotes gated by HITL)*
5. `FIN-002` — Invoice Preparation Agent *(prepares draft GST invoices for `H08`/`H01` verification)*
6. Optional 6th agent: `SUP-002` — Customer Query Agent *(activated ONLY when `POC_ENABLE_SUPPORT_ROUTING=true`; all other 94–95 agents stay paused)*.

Budget limits are configured via ENV / AWS Secrets Manager (`MONTHLY_BUDGET_HARD_LIMIT_INR`, `MONTHLY_AI_API_LIMIT_INR`, `BUDGET_ALLOW_LIMIT_OVERRIDE`, `BUDGET_HARD_FREEZE_ENABLED=false`) so spend alerts notify `H01` while `/api/v1/system/emergency-stop` provides instant kill-switch control rather than an unchangeable hard freeze.

## Phase 4: Scale to Wave-1 (`15–20` Active Revenue & Support Agents) -> Live Operations
Once the 5-agent POC produces verified discovery meetings, HITL-approved proposals, and milestone deliveries inside the INR `25,000` warning tier, enable Wave-1 Marketing (`MKT-004/006/009` + Media Studio 2.0) and Support (`SUP-003/005/008`) schedules incrementally.
