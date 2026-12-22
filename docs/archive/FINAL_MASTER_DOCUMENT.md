# RKS AI AUTOMATION OS – CONSOLIDATED MASTER PROJECT DOCUMENT (v1.0)
## One Company. One Platform. One AI Workforce.

**Master Project Name:** RKS AI Automation OS (incorporating RKS Autonomous Company 1.0)  
**Legal Entity:** RKS Global AI Consulting Pvt. Ltd.  
**Founder & CEO:** Ramakant Singh  
**Document Version:** 1.0 — Finalized Consolidated Master Source of Truth  
**Status:** Finalized Plan & Architecture (Pending Founder Execution Sign-Off)  
**Date:** 2026-12-16  
**Target Market:** Global (India, USA, UK & International Enterprise Services)  
**Operating Model:** Internal-First • Human-in-the-Loop (HITL) • Monthly Technology Budget INR 25,000–50,000 (Hard Ceiling INR 50,000)

---

## 1. Executive Vision & Project Consolidation

RKS AI Automation OS transforms **RKS Global AI Consulting Pvt. Ltd.** into a unified, AI-operated global technology enterprise where **100 specialized AI agents** execute operational work across **10 departments** under **1 central AI CEO (`MGT-001`)** and **10 configurable human supervisory seats (`H01`–`H10`)**, while the Founder retains complete strategic visibility, financial governance, and final approval authority.

### 1.1 Six Consolidated Workstreams (One Company, One Repository)
| Workstream | Consolidated Role in RKS AI Automation OS |
| :--- | :--- |
| **1. RKS Global Autonomous Company (1.0)** | Core platform: 100 AI agents, 10 human seats, 10 departments, LangGraph + FastAPI + Next.js Command Center |
| **2. Corporate Governance — OPC Conversion** | Legal & compliance workstream (read-only feasibility, MCA/GST/PAN/DPIIT continuity, CA/CS coordination) |
| **3. AI-First IT Services & Consulting** | Primary global revenue engine (Data Engineering, Microsoft Fabric, Power BI/SSRS, Enterprise AI/RAG, Automation, Software Dev) |
| **4. n8n Workflow & Quotation Architecture** | Automation backbone (`WF01`–`WF15`) + Service Catalogue, Rate Cards, Quotation & Proposal Management |
| **5. AWS & Shared Infrastructure** | Centralized AWS + PostgreSQL/`pgvector` + Redis + S3 + Secrets Manager + Docker + Prometheus/Grafana |
| **6. RKS AI Products Ecosystem** | Reusable AI products & SaaS (`RKS AI Automation OS`, `RKS AI Media Studio`, `RKS RAG / Enterprise AI`, `RKS Workflow Solutions`, `AI Agent Solutions`) |

### 1.2 Explicit Exclusions (Out of Scope)
The following initiatives are **explicitly excluded** from this consolidated master project (their existing files/data remain untouched and are never deleted):
- **Real Estate AI Agent-2**
- **TelegramView**
- **Telegram** (and Telegram bots/connectors)

---

## 2. Corporate Structure Workstream — OPC Conversion & Governance

- **Scope:** Review current Pvt. Ltd. shareholding/directorship structure, assess legal eligibility and tax/GST/PAN/banking/DPIIT Startup Recognition continuity for potential One Person Company (OPC) conversion, and track CA/CS filings and compliance checklists inside the Governance module.
- **Strict Legal Rule:** RKS Global AI Consulting Pvt. Ltd.'s legal entity, statutory records, and registrations are **never** altered automatically or without formal legal/CA/CS review, statutory filings, and explicit Founder sign-off.

---

## 3. AI-First IT Services, Consulting & Revenue Engine

### 3.1 Core Service Verticals
| Business Vertical | Core Capabilities |
| :--- | :--- |
| **Data Engineering** | SQL Server / PostgreSQL, SSIS, ETL/ELT, Medallion Data Pipelines |
| **Microsoft Fabric** | Lakehouse, Warehouse, OneLake, Direct Lake, Enterprise Migration |
| **Business Intelligence** | Power BI, DAX Semantic Models, SSRS-to-Power BI Migration, Executive Reporting |
| **Enterprise AI** | Private RAG, Document Intelligence, LLM Systems, Evaluation Harnesses |
| **AI Automation** | Self-Hosted n8n Workflows, Multi-Agent Systems, Business Process Automation |
| **Software Development** | Next.js/React Web Apps, FastAPI/Python Microservices & APIs |
| **AI Consulting** | Enterprise AI Architecture, Strategy, Governance & Implementation |

### 3.2 Revenue Models & End-to-End Customer Lifecycle
- **Models:** Fixed-price implementation projects, monthly retainers, dedicated engineering capacity, consulting engagements, AI automation implementation, SaaS subscriptions, and maintenance/support contracts.
- **10-Stage Acquisition-to-Retention Loop:** Target Company Discovery → Decision Maker Research → Requirement Identification → CRM Registration → Personalized Outreach Draft (HITL Approved) → Follow-up & Meeting Prep → Technical Proposal & Quotation → Approved Contract & Onboarding → Delivery & Support → Repeat Business / Retainers.

---

## 4. RKS AI Products Ecosystem (Shared Core, Isolated Data)

All RKS AI products share centralized authentication, model routing, cost control, and observability while maintaining strict **logical customer and product data boundaries** (`tenant_id` / `product_code` isolation):

| Product Initiative | Scope & Integration Strategy |
| :--- | :--- |
| **RKS AI Automation OS** | Internal autonomous enterprise control plane (this core repository) |
| **RKS AI Media Studio 2.0** | Sibling project at `c:\Projects\Github\RKS_AI_Media_Studio-` (FastAPI + React + FFmpeg + SQLite v16 + cost ledger); integrated via REST adapter (`MKT-008/009/010`) without rebuilding FFmpeg pipelines |
| **RKS RAG / Enterprise AI** | Reusable `pgvector` document ingestion, untrusted-data isolation, and citation RAG services |
| **RKS Workflow Solutions** | Productized, reusable n8n automation templates (`WF01`–`WF15`) |
| **AI Agent Solutions** | Reusable, industry-neutral agent workflows packaged from the 100-agent framework |

Each product maintains its own roadmap, backlog, pricing model, database boundaries, deployment configuration, documentation, and support workflow.

---

## 5. Phase 0 Infrastructure & Environment Audit (Observed Facts)

### 5.1 Local Development Workstation (`2026-12-16`)
| Component | Observed State | Architectural Consequence |
| :--- | :--- | :--- |
| **Workspace** | `c:\Projects\Github\RKS_GLOBAL_AI_AUTONOMOUS_COMPANY` | **Phase 0 baseline:** empty directory (`no .git`). **Current verified state:** Git initialized on `main` (`0` commits yet; `.env.example`, `.gitignore`, `alembic.ini`, `agent_definitions/`, `backend/`, `docs/`, `migrations/` untracked in working tree), `.venv` installed, `d23b6a6344b1_initial_schema.py` applied to `rks_autonomous_dev.db` |
| **Compute** | Windows (`10.0.26300-SP0`), 12 CPUs, **7.68 GB RAM** (~0.95 GB free), 40.01 GB disk free | Tight RAM: **avoid running local Ollama LLMs on dev laptop**; use deterministic rules + cloud APIs in dev, run full Docker stack on AWS EC2 |
| **Python / Node** | Python **3.11.9** (`.venv` installed), Node **v26.13.0**, npm **11.20.0** | Use `npm.cmd` in PowerShell (execution policy blocks `npm.ps1`) |
| **PostgreSQL (Local)** | **PostgreSQL 18.6** (`C:\Program Files\PostgreSQL\18`), no local `pgvector` DLLs | SQLAlchemy `EmbeddingVector` uses `VECTOR(384)` on PostgreSQL and `JSON` on SQLite so local dev/tests run cleanly without losing production `pgvector` |
| **Docker / AWS / Redis** | Not installed locally (`docker`, `aws`, `redis-server` absent) | Docker/AWS configs target AWS EC2 hosts; local dev runs with SQLite WAL + in-process queue fallback when `REDIS_URL` is blank |
| **Sibling Repo** | `c:\Projects\Github\RKS_AI_Media_Studio-` | Verified FastAPI + React + FFmpeg (`http://127.0.0.1:8000/api/*`); integrated via adapter |
| **Remote / Secrets** | No AWS/n8n/Prod DB/LLM keys in workspace env | No paid calls attempted; remote `t3.micro` AWS/n8n/Postgres audit requires read-only credentials or SSH output from Founder |

### 5.2 AWS Infrastructure Correction & Reuse Plan
- **Preserve Existing `t3.micro` Unchanged:** Existing `t3.micro` (1 vCPU, 1 GiB RAM) cannot safely run Next.js + FastAPI + LangGraph workers + PostgreSQL + `pgvector` + Redis + Prometheus/Grafana alongside n8n. Keep `t3.micro` isolated for existing n8n workflows and deploy the RKS AI Automation OS control plane on a dedicated `t3.medium` (4 GiB RAM) or `t3.large` (8 GiB RAM) instance (or separated DB).
- **Zero-Overwrite Rule:** Never overwrite or delete existing n8n workflows, PostgreSQL databases, Git branches, or RKS AI Media Studio data without explicit approval.

---

## 6. Unified System Architecture (Modular Monolith + Bounded Workers)

```mermaid
flowchart TB
    UI["L1: RKS Command Center (Next.js / React / TypeScript / Tailwind)"]
    GW["L2: FastAPI Gateway (Argon2id Auth • JWT + CSRF • 10-Seat RBAC • Rate Limit)"]
    subgraph CP["L3: AI Control Plane & Business Services"]
        CEO["AI CEO Orchestrator (MGT-001 + LangGraph Checkpoints)"]
        REG["100-Agent Registry & 10-Dept Manager"]
        QUOT["Quotation, Rate Card & Proposal Engine"]
        HITL["Human Approval Engine (HITL Policy Gate)"]
        BUD["Atomic Cost & Budget Controller (INR 50,000 Hard Cap)"]
        RTR["Model Router (Deterministic -> Gemini -> DeepSeek -> OpenAI -> Ollama)"]
        OPC["Corporate / OPC & Product Boundaries"]
    end
    subgraph EX["L4: Mixed Execution & Automation"]
        SCHED["Scheduler (10 Always-On / 25 Cron / 50 On-Demand / 15 Event)"]
        Q["Redis Queue + DLQ + Concurrency Limiter (Default=5)"]
        W["Stateless Agent Worker Pool"]
        N8N["Self-Hosted n8n Engine (WF01–WF15)"]
    end
    subgraph DATA["L5: Shared Data, Products & Observability"]
        PG["PostgreSQL + pgvector (Isolated Logical Boundaries)"]
        S3["AWS S3 + Secrets Manager"]
        MEDIA["RKS AI Media Studio 2.0 Adapter"]
        OBS["OpenTelemetry • Prometheus • Grafana • Redacted JSON Logs"]
    end

    UI --> GW --> CP
    CEO --> Q --> W
    SCHED --> Q
    W --> RTR --> BUD
    W --> HITL
    W --> N8N
    W --> MEDIA
    CP --> PG
    W --> PG
    W --> S3
    CP --> OBS
    W --> OBS
```

---

## 7. 100 AI Agents & 10 Human Supervisory Seats (10:1 Ratio)

### 7.1 Ten Actual Human Employees Target & Ten Configurable Supervisory Seats (`H01`–`H10`)
- **Organizational Target vs. Seats:** Target organization is **10 actual human employees**, mapped onto **10 configurable supervisory seats (`H01`–`H10`)**.
- **Multi-Seat & Separate Headcount Reporting:** Existing employees may hold multiple seats simultaneously (`user_roles`). Actual active human headcount (`users` count) is always tracked and reported separately from occupied supervisory seats—unfilled seats remain `unassigned` (never fabricated) and escalate to `H01`. Time-bounded delegation validates `valid_from <= now <= valid_until`.
- **Seats:** `H01` Founder / CEO • `H02` AI Operations Manager • `H03` Sales Manager • `H04` Marketing Manager • `H05` Technical Architect • `H06` Development Lead • `H07` Data & BI Lead • `H08` Finance & Admin Manager • `H09` Customer Success Manager • `H10` HR & Quality Manager.

### 7.2 Exact 100 Specialized AI Agents (`MGT-001`..`OPS-007`)
*(Full schemas, tools, timeouts, caps, and instructions in [AGENT_WORKFORCE_REGISTER.md](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/docs/AGENT_WORKFORCE_REGISTER.md) and [agents_100.json](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/agent_definitions/agents_100.json).)*

| Dept | Name | Seat | Count | Exec Mix (`always_on` / `sched` / `event` / `on_demand`) |
| :---: | :--- | :---: | :---: | :---: |
| `MGT` | Management & Strategy (`MGT-001`..`008`) | `H01` | **8** | 5 / 2 / 1 / 0 |
| `SAL` | Sales & Lead Generation (`SAL-001`..`015`) | `H03` | **15** | 1 / 3 / 3 / 8 |
| `MKT` | Marketing & Branding (`MKT-001`..`012`) | `H04` | **12** | 0 / 4 / 0 / 8 |
| `DEV` | Software Development (`DEV-001`..`015`) | `H06` | **15** | 0 / 1 / 3 / 11 |
| `DAT` | Data Engineering & BI (`DAT-001`..`010`) | `H07` | **10** | 0 / 3 / 0 / 7 |
| `SUP` | Customer Support (`SUP-001`..`010`) | `H09` | **10** | 1 / 2 / 5 / 2 |
| `FIN` | Finance & Accounting (`FIN-001`..`008`) | `H08` | **8** | 0 / 6 / 0 / 2 |
| `HR` | HR & Recruitment (`HR-001`..`007`) | `H10` | **7** | 0 / 1 / 1 / 5 |
| `RND` | Research & Innovation (`RND-001`..`008`) | `H05` | **8** | 0 / 2 / 0 / 6 |
| `OPS` | Operations & Administration (`OPS-001`..`007`) | `H02` | **7** | 3 / 1 / 2 / 1 |
| **TOTAL** | **10 Departments** | **10** | **100** | **10 + 25 + 15 + 50 = 100** |

---

## 8. n8n Workflow Library (`WF01`–`WF15`) & Quotation Architecture

### 8.1 15 Core n8n & LangGraph Business Workflows
| Code | Workflow | Trigger / Primary Actors | HITL Gate |
| :---: | :--- | :--- | :--- |
| `WF01` | Lead Discovery | Scheduled / `SAL-002` | Autonomous (internal) |
| `WF02` | Lead Qualification | Event / `SAL-003`, `SAL-006`, `SAL-007` | Autonomous (internal) |
| `WF03` | CRM Registration | Event / `SAL-008` | Autonomous (internal) |
| `WF04` | Email Outreach Approval | On-demand / `SAL-009` | **Mandatory (`H03`/`H01`)** |
| `WF05` | Sales Follow-up | Scheduled / `SAL-010` | **Mandatory (`H03`/`H01`)** |
| `WF06` | Meeting Scheduling | Event / `SAL-012` | Review if external invite |
| `WF07` | Proposal Generation | On-demand / `SAL-011` | **Mandatory (`H03`+`H01`)** |
| `WF08` | Quotation Generation | On-demand / `SAL-011`, `SAL-013`, `FIN-001` | **Mandatory (`H03`+`H01`)** |
| `WF09` | Client Onboarding | Event / `SUP-008`, `OPS-002` | Review before external send |
| `WF10` | Project Management | Event / `OPS-002`, `DEV-001`, `DAT-001` | Deployments require `H06`+`H01` |
| `WF11` | Invoice Preparation | On-demand / `FIN-002`, `FIN-006` | **Mandatory (`H08`+`H01`)** |
| `WF12` | Payment Follow-up | Scheduled / `FIN-004` | **Mandatory (`H08`)** |
| `WF13` | Customer Support | Event / `SUP-002`..`007` | **Mandatory (`H09`)** for outbound WhatsApp/Email |
| `WF14` | Marketing Content | On-demand & Scheduled / `MKT-003`..`010` + Media Studio | **Mandatory (`H04`/`H01`)** before publish |
| `WF15` | Management Reporting | Scheduled / `OPS-007`, `MGT-002`, `MGT-008` | Autonomous read-only digest |

### 8.2 Quotation & Rate-Card Architecture
The Quotation & Proposal engine supports:
- Service catalogue & configurable role/vertical rate cards (Data Eng, Fabric, Power BI, Enterprise AI, n8n Automation, Software Dev).
- Client details, project scope, resource & engineering hour estimates.
- One-time implementation fees vs. Monthly Recurring Charges (MRC / retainers / SaaS).
- GST / multi-currency tax calculation configuration (`INR`, `USD`, `GBP`).
- Discount approval gates, proposal/quotation PDF generation (stored in S3/artifacts), version history, and approval + delivery tracking.
- **Strict Rule:** AI generates draft estimates and proposals; **final pricing, discounts, and contractual commitments require human approval**.

---

## 9. Database, Semantic Memory & Data Governance

Implemented in SQLAlchemy 2.x (`backend/models/`) and Alembic (`migrations/versions/d23b6a6344b1_initial_schema.py` → `27f54f643f6f` → `e252293d7d8a`) with **54 normalized tables** (`41` core foundation tables + `7` Phase 2 quotation/product/OPC/expense tables + `6` Module 25 ADM tables) across Identity/RBAC, Workforce/Short-Term Memory, Orchestration/Workflows, Approvals/Budget/Audit, Business CRM/Proposals/Projects/Invoices/Tickets/HR/ADM, and `pgvector` Knowledge Chunks.

- **Logical Boundaries:** Every table carries `tenant_id`; product/customer records maintain logical separation so customer data is never leaked across products or tenants.
- **Memory Separation:** Short-term `agent_memory` (TTL-bound) is strictly isolated from `agent_versions.system_instructions` and confidential customer data.

*(All `54` tables—including the `7` Phase 2 commercial/OPC tables and `6` Module 25 ADM tables—are implemented in Alembic migrations. See [DATABASE_SCHEMA_INVENTORY.md](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/docs/DATABASE_SCHEMA_INVENTORY.md).)*

---

## 10. Model Router, Hard INR 50,000 Budget & Security Governance

- **Provider-Independent Model Router (`backend/routing/model_router.py`):** Routes deterministic rules first (`₹0`), then economical Gemini Flash, then DeepSeek/OpenAI for complex reasoning/coding, or Ollama for private workloads when hardware permits. Never calls unconfigured providers without credentials & budget reservation.
- **Atomic Budget Controller (`backend/budgeting/service.py`):** Locks `budget_policies` (`SELECT ... FOR UPDATE`), enforces daily (`₹2,500`), agent, and department caps, an `ai_api` monthly sub-allocation (`₹20,000` matching the exact sum of all 10 department caps and all 100 agent caps so allocations can never bypass the global ceiling), tiered monthly gates (`₹25,000` warning • `₹35,000` non-essential review • `₹42,500` Founder override required), and an **absolute `₹50,000` hard cap** (no runtime flag bypasses `₹50,000`), plus >3× cost anomaly detection.
- **Security & HITL (`backend/security/`, `backend/approvals/`):** Argon2id hashing, JWT + HttpOnly cookies + CSRF protection, prompt-injection structural delimiters (`[UNTRUSTED_DATA ...]`), redacted JSON logs, global & department kill switches, and backend execution-time approval checks (`assert_approved_at_execution`) covering outbound emails, WhatsApp, social publishing, proposals, quotations, discounts, contracts, payments/refunds, GST/statutory filings, prod deployments, data exports, and destructive DB operations.

---

## 11. Central Command Center UI (Next.js + TypeScript + Tailwind)

Unified responsive dashboard backed strictly by live database metrics (zero fake KPIs or decorative mock charts):
- **Navigation Modules (25 Consolidated Modules — 24 Core + Module 25 ADM):**  
  1. Executive Overview • 2. AI Workforce • 3. Departments • 4. Agent Registry (with detailed agent profiles) • 5. Task Center • 6. Workflow Automation (`n8n` `WF01`–`WF15` + LangGraph) • 7. Approval Inbox • 8. Sales CRM • 9. Quotation & Proposal • 10. Marketing Center • 11. Development Projects • 12. Data & BI • 13. Customer Support • 14. Finance & GST • 15. HR & Recruitment • 16. Research & Innovation • 17. Corporate & OPC Governance • 18. Knowledge Center • 19. AI Products • 20. Integrations • 21. AI Model Management • 22. Cost & Usage • 23. Audit, Security & System Health • 24. Settings • 25. Admin, HR & Corporate Affairs (`ADM`: Company Introduction Writer, GST Return Filing Reminder, Bilingual EN/HI WhatsApp Writer, Hiring/Sales Intern JD Workspace, Offer Letter Management, Extensible Task Registry).

---

## 12. Monthly Budget Allocation (Baseline ₹40,000 / Hard Ceiling ₹50,000)

| Category | Planning Range (INR/mo) | Baseline Scenario (INR/mo) |
| :--- | :---: | :---: |
| AI APIs (Gemini, OpenAI, DeepSeek) | 10,000 – 20,000 | 15,000 |
| AWS Compute (EC2 `t3.medium`/`t3.large` + EBS) | 8,000 – 15,000 | 12,000 |
| Storage & Backups (S3 + snapshots) | 2,000 – 4,000 | 3,000 |
| Integrations (WhatsApp Business, Email SES/SMTP) | 2,000 – 4,000 | 3,500 |
| Monitoring (Self-hosted Prometheus / Grafana) | 1,000 – 2,000 | 1,500 |
| Contingency Reserve | 2,000 – 5,000 | 5,000 |
| **Total** | **25,000 – 50,000** | **40,000** |

---

## 13. Consolidated Implementation Roadmap & Acceptance Criteria

1. **Phase 0–1 (Completed/Active):** Local/infra audit, consolidated master doc, Git repo, Python `.venv`, 41-table schema & Alembic migration, 100-agent JSON catalog, Auth/RBAC, Budget Controller, Model Router, HITL Engine.
2. **Phase 2 (Next):** Extend schema for Quotations/Rate Cards/Products/OPC checklist; complete 100-agent DB seeder & FastAPI REST APIs (Auth, Agents, Depts, Tasks, Approvals, Budget, CRM, Quotations, Products, Audit, Health/Metrics).
3. **Phase 3:** AI CEO LangGraph Orchestrator (`MGT-001`), Redis + fallback queue, bounded worker pool (concurrency=5), scheduler (25 cron agents), DLQ, crash recovery, agent messaging.
4. **Phase 4:** All 10 department workflows + `WF01`–`WF15` n8n/LangGraph adapters + RKS AI Media Studio & external integration adapters + health checks.
5. **Phase 5:** Next.js 24-module RKS Command Center UI (live DB metrics, Quotation builder, Approval Inbox, Agent profiles, Kill switches).
6. **Phase 6:** Full automated test suite (unit, DB, API, security, budget, HITL, restart recovery, load, browser E2E) + Docker/AWS/Nginx/TLS/S3 backup kit + final documentation (`TEST_REPORT.md`, `API_DOCUMENTATION.md`, `DEPLOYMENT_GUIDE.md`, `USER_MANUAL.md`, `PRODUCTION_READINESS_REPORT.md`).

### Acceptance Criteria (Non-Negotiable)
All 100 agents seeded • 10 departments & 10 human seats operational • AI CEO creates/assigns/recovers persistent tasks • Multi-agent collaboration works • HITL blocks restricted actions at backend execution time • INR 50k budget enforced atomically • Model usage & audit logs recorded • Dashboard displays live DB metrics • Existing n8n & Media Studio preserved • Excluded projects (`Real Estate AI Agent-2`, `TelegramView`, `Telegram`) untouched & out of scope • All tests pass before any Founder-authorized production rollout.

---

## 14. Principal Architect Technical Input & Finalized Execution Plan

Based on the Phase 0 audit and the consolidated requirements across all three master specifications, below are our concrete architectural inputs to ensure the platform is fast to build, safe in production, and strictly within INR 25,000–50,000/month:

1. **Separate Legacy `t3.micro` from the New Control Plane:**
   - Do **not** co-locate Next.js, FastAPI, LangGraph workers, PostgreSQL + `pgvector`, Redis, and Prometheus/Grafana onto the existing `t3.micro` (1 GiB RAM). Keep `t3.micro` untouched for existing n8n workflows initially, and provision a dedicated `t3.medium` (4 GiB RAM) or `t3.large` (8 GiB RAM) host for RKS AI Automation OS.
2. **Local Workstation Constraints (7.68 GB RAM, No Docker/Redis/pgvector Locally):**
   - Local Windows dev should use Python `.venv` + SQLite WAL (with `EmbeddingVector` auto-mapping to `pgvector` `VECTOR(384)` on PostgreSQL) + in-process async queue fallback + deterministic rule engine so the entire backend, 100-agent registry, workflows, and test suite run cleanly with zero paid API waste and low memory footprint.
   - Do **not** run local Ollama LLMs on the 7.68 GB dev workstation; reserve local/containerized inference or Docker Compose full-stack verification for an AWS EC2 / Linux host with >= 8 GB RAM.
3. **Reuse RKS AI Media Studio 2.0 via REST Adapter (Zero Duplication):**
   - Connect `MKT-008`, `MKT-009`, and `MKT-010` to `c:\Projects\Github\RKS_AI_Media_Studio-` over HTTP (`/api/*`) rather than re-building FFmpeg Ken Burns rendering, trend shortlists, or video job reconciliation.
4. **Deterministic-First AI Routing (~85% Low-Cost/Free Execution):**
   - Classification, scoring (`SAL-007`), MX checks (`SAL-005`), task allocation (`MGT-004`), SLA checks (`OPS-003`), expense categorization (`FIN-003`), and budget/risk guards (`MGT-007`, `MGT-008`) run deterministically in Python (`₹0`), reserving Gemini Flash for routine writing and Pro/OpenAI/DeepSeek strictly for complex architecture, proposals, and coding.
5. **First Complete Revenue Workflow Priority:**
   - Seed all 100 agents and 10 departments on Day 1, then prove full end-to-end execution first on the revenue workflow: **Lead Discovery → Research → Qualification → CRM → Proposal → Quotation → Human Approval → Outreach → Follow-up** (`WF01`–`WF08`), followed by Support (`WF13`), Marketing + independent RKS AI Media Studio 2.0 REST integration (`WF14`), Dev/Data delivery (`WF10`), Finance (`WF11`/`WF12`), HR, and Daily Executive Reporting (`WF15`), while keeping OPC conversion strictly as a separate legal-approval workflow.
6. **Clean Product & Corporate Governance Boundaries:**
   - Add the 7 planned tables (`service_catalog_items`, `rate_cards`, `quotations`, `quotation_versions`, `products`, `corporate_compliance_items`, `expenses`) in Phase 2 so every consolidated workstream has real database persistence while maintaining strict tenant/product data isolation and leaving excluded projects (`Real Estate AI Agent-2`, `TelegramView`, `Telegram`) completely untouched.

### Action Gate & Source-of-Truth Governance
- **Master Source of Truth:** This document (`docs/FINAL_MASTER_DOCUMENT.md`) governs all future architecture, development, product integration, and operational decisions for **RKS AI Automation OS**. Separate ChatGPT project histories/files are not moved automatically and must be migrated manually if needed.
- **Pending Founder Sign-Off:** Once approved, implementation proceeds immediately from **Phase 2** (Quotation/Product/OPC schema extension + FastAPI APIs + LangGraph AI CEO Orchestrator + 10 Department Workflows + 24-Module Next.js Command Center + Automated Test Suite + Docker/AWS Deployment Kit). Production deployment remains gated on explicit Founder authorization and remote AWS/n8n/API credentials.

