# Architecture — RKS AI Automation OS (v1.0)

**Company:** RKS Global AI Consulting Pvt. Ltd. (Founder & CEO: Ramakant Singh)  
**Architectural Style:** Clean Modular Monolith (FastAPI + Next.js 16 + PostgreSQL/`pgvector` + Redis + LangGraph + n8n) engineered for AWS Staging & future horizontal worker extraction without premature microservices.

---

## 1. High-Level System Architecture

```mermaid
flowchart TB
    UI["Next.js 16 Command Center (:3000)<br/>25 Business Modules + 2 Training Portals across 9 Workflow Divisions<br/>Same-origin /api/v1/* runtime proxy + 401 session recovery"]
    API["FastAPI Control Plane (:8000)<br/>149 OpenAPI Paths • JWT (480m) + CSRF • Admin->VP->HR & 10-Seat RBAC • 600 req/min Limiter"]
    ORCH["Orchestration & AI Workforce Engine<br/>MGT-001 AI CEO (LangGraph) • 16-State Mission Engine (TAO) • L1-L4 Memory • Paperclip Capabilities • Peer Training"]
    GOV["Governance & FinOps Guardrails<br/>Atomic INR 50,000 Hard Cap (SELECT FOR UPDATE) • Fail-Closed Config • Execution-Time HITL Gates • Kill Switches"]
    DATA["Persistence & Queues<br/>PostgreSQL + pgvector (71 ORM Tables, Alembic 8f3a1c92e410) • Redis Queue / DB Fallback"]
    EXT["Integration Adapters (Fail-Closed & Honest Health Probes)<br/>n8n (WF01-WF15 HMAC) • Deterministic/Ollama/Gemini/OpenAI/DeepSeek/Groq • RKS Media Studio 2.0 • SMTP • WhatsApp • S3"]

    UI --> API
    API --> ORCH
    API --> GOV
    ORCH --> GOV
    ORCH --> DATA
    GOV --> DATA
    ORCH --> EXT
```

---

## 2. Core Design Principles & Preserved Invariants

1. **Fixed Organizational Topology:** Exactly `100` registered specialized AI agents (`10` always-on capable, `25` scheduled, `15` event-triggered, `50` on-demand; individual monthly AI caps summing to `₹20,000`), `10` canonical departments (`MGT`, `SAL`, `MKT`, `DEV`, `DAT`, `SUP`, `FIN`, `HR`, `RND`, `OPS`), and `10` configurable human supervisory seats (`H01`–`H10`, decoupled from actual employee headcount). `RND-008` (Global Market & Product Research Agent) reports directly to `MGT-001` & Founder Seat `H01`.
2. **Multi-Level Human Role Hierarchy (`Admin -> VP -> HR`) & Mixed Bounded Execution:**
   - Supports multi-employee User ID/Email logins, forced first-login password resets, self-explained profiles/skills, and rank-enforced promotion/demotion (`Admin 100 > VP 80 > HR 70 > Manager 50 > Lead 40 > Specialist 30 > Fresher 20 > Intern 10`).
   - Workers execute under strict fail-closed `WORKER_CONCURRENCY` bounds (`1–25`, default `5`) rather than 100 permanently running LLM processes.
3. **Fail-Closed Budget & Production Config (`backend/core/config.py`):**
   - Validates `warning (25k) <= review (35k) <= founder_approval (42.5k) <= monthly_hard_limit <= 50,000` and `daily_limit <= monthly_hard_limit` at startup.
   - Production mode fails closed on placeholder JWT/CSRF secrets or wildcard CORS origins.
4. **4-Layer Company Memory, Mission Engine & Hiring/Market Engines:**
   - `L1_SESSION`, `L2_ARCHIVE`, `L3_KNOWLEDGE`, `L4_PREFERENCE` (`founder_only` isolation, secret redaction before persistence, SHA-256 deduplication, contradiction versioning via `supersedes_id`).
   - End-to-end **Hiring → Interview Scorecard → Human Panel Decision (`H01`/`H10`) → Versioned Offer → Employee Onboarding** pipeline (`backend/workflows/hiring_pipeline.py`) with single-pass HITL gates.
   - **Region-Aware Commercial Profiles** (`India` INR/18% GST, `UAE` AED/USD/5% VAT + TRN metadata, `US` USD/0% Export + MSA/SOW/W-8BEN-E metadata) with regional daily HITL outreach caps (`IN: 25`, `AE: 15`, `US: 20`).
   - **Automated 10–15d Staffing + Rolling 15-Day Advance Plan** (`workforce_planner.py`) & **Global Market Research (`RND-008 -> H01`)** (`market_research_engine.py`).
5. **External Sibling & Excluded Projects Boundaries:** `RKS AI Media Studio 2.0` connects strictly via [media_studio_adapter.py](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/backend/integrations/media_studio_adapter.py). Excluded projects (`Real Estate AI Agent-2`, `TelegramView`, `Telegram`) have zero code coupling or modifications. Unconfigured channels fail closed (`PermissionError`) and never simulate external sends.

---

## 3. Repository Module Layout

| Path | Responsibility |
| :--- | :--- |
| `backend/main.py` | FastAPI lifespan, CORS, proxy-aware rate limiter, Prometheus `/metrics`, `/health`, `/ready` |
| `backend/core/` | Fail-closed Pydantic settings (`config.py`), async SQLAlchemy + SQLite WAL/PostgreSQL engine (`database.py`), structlog JSON logger (`logging.py`) |
| `backend/models/` | `71` SQLAlchemy ORM tables across `identity`, `workforce`, `orchestration`, `business`, `commercial`, `operations`, `governance`, `admin_hr`, `enterprise`, `paperclip` |
| `backend/agents/` | `seed_data.py`, `enterprise_seed.py`, idempotent `seeder.py` |
| `backend/orchestration/` | `ai_ceo.py`, `mission_engine.py`, `memory_service.py`, `queue_engine.py`, `scheduler.py`, `peer_training.py`, `workforce_planner.py`, `market_research_engine.py`, `paperclip_service.py`, `agentic_kernel.py`, `seo_auditor.py`, `claim_verifier.py` |
| `backend/routing/` | `model_router.py` (Deterministic fallback -> Ollama -> Groq/OpenRouter -> Gemini -> DeepSeek -> OpenAI with budget reconciliation) |
| `backend/budgeting/` & `backend/approvals/` | Atomic INR 50k cap (`SELECT FOR UPDATE` / asyncio tenant lock) and execution-time HITL enforcement |
| `backend/security/` | Argon2id + JWT (`480m`) + CSRF (`auth.py`), 10-seat RBAC (`rbac.py`), Admin->VP->HR hierarchy (`org_hierarchy.py`), SSRF (`ssrf.py`), prompt isolation (`prompt_defense.py`) |
| `backend/workflows/` & `backend/services/` | Region-aware Sales-to-Quotation (`WF01–WF08`), Department workflows (`WF09–WF15`), Hiring-to-Onboarding (`hiring_pipeline.py`), PDF generator (`quotation_pdf.py`) |
| `backend/api/` | Modular REST routers (`auth`, `workforce`, `orchestration`, `approvals`, `commercial`, `governance`, `admin_hr`, `enterprise`, `paperclip`) |
| `frontend/src/` | Next.js 16 + Tailwind Command Center (`page.tsx`, `ModuleViews.tsx`, `EnterpriseModules.tsx`, `PaperclipModules.tsx`, `AdminHrWorkspace.tsx`, `UserAccessManager.tsx`, `MarketResearchStudio.tsx`, `TrainingWorkspace.tsx`, `lib/api.ts`) |
| `migrations/` & `scripts/` | Reversible `6`-revision Alembic migrations (`8f3a1c92e410`), DB seed, local launcher, Docker/S3 staging & rollback scripts |
