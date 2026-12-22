# Architecture — RKS AI Automation OS (v1.0)

**Company:** RKS Global AI Consulting Pvt. Ltd. (Founder & CEO: Ramakant Singh)  
**Architectural Style:** Clean Modular Monolith (FastAPI + Next.js 16 + PostgreSQL/`pgvector` + Redis + LangGraph + n8n) designed for future horizontal worker extraction without premature microservices.

---

## 1. High-Level System Architecture

```mermaid
flowchart TB
    UI["Next.js 16 Command Center (:3000)<br/>25 Business Modules + 2 Training Modules across 9 Workflow Divisions<br/>Same-origin /api/v1/* reverse proxy rewrite"]
    API["FastAPI Control Plane (:8000)<br/>101 OpenAPI Paths • JWT + CSRF • 10-Seat RBAC • 600 req/min Proxy Rate Limiter"]
    ORCH["Orchestration & AI Workforce Engine<br/>MGT-001 AI CEO (LangGraph) • 16-State Mission Engine (TAO) • L1-L4 Memory • Bounded Batch (5)"]
    GOV["Governance & FinOps Guardrails<br/>Atomic INR 50,000 Hard Cap (SELECT FOR UPDATE) • Execution-Time HITL Gates • Kill Switches"]
    DATA["Persistence & Queues<br/>PostgreSQL + pgvector (64 ORM Tables, Alembic d7c7365693f3) • Redis Queue / DB Fallback"]
    EXT["Integration Adapters (Honest Health Probes)<br/>n8n (WF01-WF15 HMAC) • Gemini/OpenAI/DeepSeek/Ollama/Deterministic • RKS Media Studio 2.0 • SMTP • WhatsApp • S3"]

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

1. **Fixed Organizational Topology:** Exactly `100` registered specialized AI agents (`10` always-on capable, `25` scheduled, `15` event-triggered, `50` on-demand), `10` canonical departments (`MGT`, `SAL`, `MKT`, `DEV`, `DAT`, `SUP`, `FIN`, `HR`, `RND`, `OPS`), and `10` configurable human supervisory seats (`H01`–`H10`, decoupling human employee headcount from seat assignments).
2. **Mixed Resource-Efficient Execution:** Does NOT run 100 permanent LLM daemons. Workers run under bounded concurrency (`5` concurrent tasks by default), `croniter` schedules, event dispatch, or on-demand triggers.
3. **4-Layer Company Memory + Mission Engine (`backend/orchestration/memory_service.py`, `mission_engine.py`):**
   - `L1_SESSION`, `L2_ARCHIVE`, `L3_KNOWLEDGE`, `L4_PREFERENCE` (`founder_only` RBAC isolation, secret redaction before write, SHA-256 deduplication, contradiction versioning via `supersedes_id`, <=400-token compressed retrieval).
   - 16-state durable Mission Lifecycle (`CREATED`..`COMPLETED` + `REVISION_REQUESTED`, `RECOVERY_AFTER_RESTART`), `MGT-001 -> Dept Director -> Specialists` delegation, and 7-phase Think–Act–Observe (`THINK -> SELECT_TOOL -> CHECK_PERMISSION -> EXECUTE -> OBSERVE -> VALIDATE -> COMPLETE`) execution bounded by skill-department allowlists and budget locks.
4. **₹50 Crore Revenue Strategy Overlay (`ENG-01..03` + `FITNEX-INC`):** Strictly separates `Pipeline`, `Weighted Pipeline`, `Signed Contract TCV`, `Booked FY1 Contribution` (`<= TCV`), `Recognized Revenue`, and `Cash Collected` / `Outstanding Receivables`. Keeps FitNex isolated at `₹0` committed target.
5. **External Sibling & Excluded Projects Boundaries:** `RKS AI Media Studio 2.0` connects strictly via [media_studio_adapter.py](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/backend/integrations/media_studio_adapter.py). Excluded projects (`Real Estate AI Agent-2`, `TelegramView`, `Telegram`) have zero code coupling or references.

---

## 3. Repository Module Layout

| Path | Responsibility |
| :--- | :--- |
| `backend/main.py` | FastAPI lifespan, CORS, proxy-aware rate limiter, Prometheus `/metrics`, `/health`, `/ready` |
| `backend/core/` | Typed Pydantic settings (`config.py`), async SQLAlchemy + SQLite WAL/PostgreSQL engine (`database.py`), structlog JSON logger (`logging.py`) |
| `backend/models/` | 64 SQLAlchemy ORM tables across `identity`, `workforce`, `orchestration`, `business`, `commercial`, `operations`, `governance`, `admin_hr`, `enterprise` |
| `backend/agents/` | `seed_data.py`, `enterprise_seed.py`, idempotent `seeder.py` |
| `backend/orchestration/` | `ai_ceo.py` (LangGraph), `mission_engine.py`, `memory_service.py`, `queue_engine.py`, `scheduler.py` |
| `backend/routing/` | `model_router.py` (Deterministic fallback -> Ollama -> Gemini -> DeepSeek -> OpenAI with budget reconciliation) |
| `backend/budgeting/` & `backend/approvals/` | Atomic INR 50k cap (`SELECT FOR UPDATE` / asyncio tenant lock) and execution-time HITL enforcement |
| `backend/security/` | Argon2id + JWT + HMAC-SHA256 CSRF (`auth.py`), 10-seat RBAC (`rbac.py`), SSRF IP guard (`ssrf.py`), prompt isolation (`prompt_defense.py`) |
| `backend/workflows/` & `backend/services/` | Sales-to-Quotation (`WF01–WF08`), Department workflows (`WF09–WF15`), PDF generator (`quotation_pdf.py`) |
| `backend/api/` | Modular REST routers (`auth`, `workforce`, `orchestration`, `approvals`, `commercial`, `governance`, `admin_hr`, `enterprise`) |
| `frontend/src/` | Next.js 16 + Tailwind responsive Command Center (`page.tsx`, `ModuleViews.tsx`, `EnterpriseModules.tsx`, `AdminHrWorkspace.tsx`, `TrainingWorkspace.tsx`, `lib/api.ts`) |
| `migrations/` & `scripts/` | Reversible Alembic migrations (`d7c7365693f3`), DB seed, local launcher (`start_local_rks.ps1`), Docker/S3 staging & rollback scripts |
