# RKS Global AI – Autonomous Company 1.0: Master Architecture

**Document Status:** Consolidated Architecture (Aligned with `FINAL_MASTER_DOCUMENT.md` v1.0)  
**Company:** RKS Global AI Consulting Pvt. Ltd.  
**Founder & CEO:** Ramakant Singh  
**Product:** RKS AI Automation OS (incorporating RKS Autonomous Company 1.0)  
**Target Operating Model:** Internal-First, Global Market, Human-in-the-Loop, INR 25,000–50,000/month Budget (Absolute Hard Ceiling INR 50,000)

---

## 1. Architectural Principles

1. **Modular Monolith First, Scale Workers Independently:**  
   Avoid premature microservices. Build a clean, modular Python/FastAPI backend with strict domain boundaries (`orchestration`, `agents`, `departments`, `approvals`, `budgeting`, `integrations`, `monitoring`) and stateless Redis-backed worker pools that can scale horizontally as workload grows.
2. **100 Registered Agents ≠ 100 Always-Running Processes:**  
   All 100 agents are registered, versioned, and permissioned in PostgreSQL from Day 1. Execution uses a mixed trigger model (10 always-on capable, 25 scheduled, 50 on-demand, 15 event-triggered) running on a bounded worker pool (default concurrency: `5` concurrent agent tasks).
3. **Database as the Single Source of Truth:**  
   PostgreSQL + `pgvector` persists all agent definitions, tasks, checkpoints, approvals, usage ledgers, CRM/business data, knowledge chunks, and audit trails. Redis handles transient queuing, distributed locks, and rate limiting.
4. **Backend-Enforced Governance & Budget Hard-Stops:**  
   Budget ceilings (INR 25k / 35k / 42.5k / 50k), RBAC, least-privilege tool access, and Human-in-the-Loop (HITL) approvals are enforced atomically in backend services—never solely in UI or prompts.
5. **Reuse Before Rebuild:**  
   Preserve and connect existing AWS infrastructure, self-hosted n8n workflows, PostgreSQL databases, and the sibling **RKS AI Media Studio 2.0** (`c:\Projects\Github\RKS_AI_Media_Studio-`) via clean REST/webhook adapters.
6. **Provider-Independent AI Routing with Graceful Fallbacks:**  
   Route tasks by complexity, latency, sensitivity, and token budget across Gemini, OpenAI, DeepSeek, Ollama-compatible local endpoints, or deterministic rule-based code—never calling unconfigured or unauthorized providers.

---

## 2. High-Level System Architecture

```mermaid
flowchart TB
    subgraph L1["L1: RKS Command Center (Next.js / React / TypeScript / Tailwind)"]
        UI["25-Module Responsive Dashboard<br/>Executive Overview • Approvals • Workforce • CRM • Quotations • ADM • Cost & Health"]
    end

    subgraph L2["L2: API Gateway & Identity (FastAPI)"]
        AUTH["Auth (JWT/Session + CSRF) • 10-Seat RBAC • Delegation"]
        API["Versioned REST & SSE/WebSocket APIs • Rate Limiting • Validation"]
    end

    subgraph L3["L3: AI Control Plane & Governance"]
        CEO["AI CEO Orchestrator (MGT-001) + LangGraph State Machine"]
        REG["Agent Registry (100 Agents) & Department Manager (10 Depts)"]
        SCHED["Central Scheduler (Cron/Interval) & Event Bus"]
        APP["Human Approval Engine (HITL Queue & Policy Gate)"]
        BUD["Cost & Budget Controller (Atomic Reservation + INR 50K Hard Cap)"]
        RTR["Provider-Independent AI Model Router"]
    end

    subgraph L4["L4: Execution & Automation"]
        Q["Redis Task Queue + DLQ + Concurrency Limiter (Default=5)"]
        W["Stateless Agent Worker Pool (LangGraph Checkpointed Runs)"]
        N8N["Existing Self-Hosted n8n (Webhooks & Scheduled Workflows)"]
    end

    subgraph L5["L5: Persistence, Memory & Knowledge"]
        PG["PostgreSQL + pgvector<br/>Business Entities • Tasks • Audit • Knowledge Chunks"]
        S3["AWS S3 (Artifacts, Docs, Backups)"]
        SEC["AWS Secrets Manager / Env Secrets"]
    end

    subgraph L6["L6: External Integrations & Telemetry"]
        EXT["WhatsApp Business • Email • Google Workspace • GitHub<br/>LinkedIn • Instagram • Accounting/CRM • RKS AI Media Studio"]
        OBS["OpenTelemetry • Prometheus • Grafana • Structured JSON Logs"]
    end

    UI --> AUTH
    UI --> API
    AUTH --> API
    API --> CEO
    API --> APP
    API --> REG
    CEO --> REG
    CEO --> BUD
    CEO --> APP
    CEO --> Q
    SCHED --> Q
    Q --> W
    W --> RTR
    W --> BUD
    W --> APP
    W --> N8N
    W --> PG
    N8N --> EXT
    W --> EXT
    CEO --> PG
    REG --> PG
    APP --> PG
    BUD --> PG
    W --> S3
    L2 --> SEC
    L3 --> OBS
    L4 --> OBS
```

---

## 3. Sixteen Core Architectural Subsystems (A–P)

| ID | Subsystem | Responsibility | Primary Technology |
| :--- | :--- | :--- | :--- |
| **A** | **RKS Command Center** | 25-module responsive web dashboard (24 Core + Module 25 ADM) for Founder & 10 seats | Next.js, React, TypeScript, Tailwind CSS |
| **B** | **Authentication & Authorization** | MFA-ready login, 10 supervisory seats, multi-role mapping, delegation | FastAPI, JWT/HttpOnly cookies, Argon2id, RBAC |
| **C** | **AI CEO Orchestrator** | Objective decomposition, planning, routing, verification, consolidation | LangGraph, PostgreSQL checkpointer, `MGT-001` |
| **D** | **Agent Registry** | 100 versioned agent definitions, schemas, tools, evaluations, status | PostgreSQL (`agents`, `agent_versions`, `agent_tools`) |
| **E** | **Agent Execution Engine** | Mixed triggers, Redis queue, bounded concurrency, retries, DLQ, recovery | Python async workers, Redis, Celery/ARQ/Dramatiq-style worker |
| **F** | **Department Management** | 10 departments, KPIs, department budgets, emergency stop controls | FastAPI domain module + PostgreSQL |
| **G** | **Task Management** | Task DAGs, dependencies, idempotency keys, SLAs, cancellation | PostgreSQL (`tasks`, `task_dependencies`, `task_assignments`) |
| **H** | **Workflow Automation** | Trigger & receive webhooks/jobs from existing n8n instance | n8n REST/Webhook adapter, signed HMAC payloads |
| **I** | **Human Approval Engine** | Risk-gated action pausing, approval inbox, execution resumption | PostgreSQL (`approvals`, `approval_history`) + LangGraph interrupt |
| **J** | **AI Model Router** | Multi-provider selection, fallback chains, deterministic-first routing | Gemini, OpenAI, DeepSeek, Ollama adapters |
| **K** | **Cost & Budget Controller** | Atomic INR reservation, reconciliation, tiered thresholds, anomaly alerts | PostgreSQL `SELECT FOR UPDATE` / Redis atomic counters |
| **L** | **Agent Memory System** | Short-term run/session scratchpad isolated from long-term instructions | PostgreSQL (`agent_memory`) + Redis TTL cache |
| **M** | **Knowledge Management** | Untrusted doc ingestion, sanitization, chunking, semantic RAG | `pgvector` (`knowledge_chunks`), S3 document store |
| **N** | **Integration Management** | Modular adapters with health checks & credential verification | WhatsApp, Email, Google Workspace, GitHub, S3, RKS Media Studio |
| **O** | **Monitoring & Audit** | Immutable-style audit trail, OpenTelemetry traces, metrics, kill switches | OpenTelemetry, Prometheus, Grafana, JSON logs |
| **P** | **Business Intelligence Dashboard** | Live DB-backed metrics for Sales, Finance, Support, Delivery, Spend | PostgreSQL aggregate views + Next.js charts |

---

## 4. Proposed Repository Structure

```text
rks-autonomous-company/
├── frontend/                     # Next.js (App Router), TypeScript, Tailwind CSS
├── backend/
│   ├── api/                      # FastAPI routers, middleware, SSE/WS endpoints
│   ├── core/                     # Config, database, Redis, logging, exceptions
│   ├── models/                   # SQLAlchemy 2.x ORM models
│   ├── schemas/                  # Pydantic v2 request/response & agent I/O schemas
│   ├── services/                 # Domain services (users, tasks, knowledge, CRM)
│   ├── repositories/             # Data access layer with tenant isolation
│   ├── security/                 # Auth, RBAC, prompt-injection defense, sandbox
│   ├── orchestration/            # AI CEO LangGraph graphs, checkpoints, messaging
│   ├── agents/                   # Agent runtime, tool registry, seed loader
│   ├── departments/              # 10 department policies & workflow definitions
│   ├── integrations/             # n8n, WhatsApp, Email, GitHub, S3, Media Studio
│   ├── approvals/                # HITL queue, risk policy, delegation
│   ├── budgeting/                # Atomic INR reservation, ledger, caps, alerts
│   └── monitoring/               # OpenTelemetry, Prometheus metrics, health checks
├── migrations/                   # Alembic versioned migrations + pgvector setup
├── agent_definitions/            # Declarative YAML/JSON seed specs for 100 agents
├── workflows/                    # LangGraph & n8n workflow templates
├── infrastructure/
│   ├── docker/                   # Dockerfiles (backend, worker, frontend)
│   └── aws/                      # EC2, RDS/PG, S3, IAM, Secrets Manager, Nginx/TLS
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── security/
│   └── e2e/
├── scripts/                      # Seed scripts, backup verification, CLI utils
├── docs/                         # Architecture, audit, roadmap, runbooks
├── .env.example
├── docker-compose.yml
└── README.md
```

---

## 5. RKS AI Media Studio & Legal/Exclusion Boundaries

A sibling project exists locally at `c:\Projects\Github\RKS_AI_Media_Studio-` (RKS AI Media Studio 2.0: FastAPI + React + FFmpeg + SQLite v16, listening on port `8000` when launched).
- **Independent Application & Reuse Principle:** Keep RKS AI Media Studio 2.0 as an independent application. Marketing agents (`MKT-008` Reel Script, `MKT-009` Video Production Coordinator, `MKT-010` Social Media Publishing) integrate solely via REST APIs and **never** duplicate or overwrite its FFmpeg rendering, Ken Burns motion, trend shortlisting, or local database.
- **Integration Boundary:** `backend/integrations/media_studio_adapter.py` communicates over HTTP REST (`/api/*`) using `RKS_MEDIA_STUDIO_BASE_URL` (disabled/unconfigured if not reachable), mapping Marketing tasks to Media Studio jobs and reflecting HITL approvals.
- **OPC Legal Separation & Exclusions:** Corporate OPC conversion remains an independent legal-approval compliance workflow (no automated entity changes). Excluded projects (`Real Estate AI Agent-2`, `TelegramView`, `Telegram`) are never imported, referenced, or modified.

---

## 6. Deployment Topology (Recommended Separation)

Because the existing AWS EC2 instance is documented as a `t3.micro` (1 GB RAM) hosting existing n8n/PostgreSQL workloads:
1. **Preserve Existing `t3.micro` Unchanged** for existing n8n workflows during initial rollout (or treat it as the dedicated legacy n8n bridge node after capacity audit).
2. **Deploy Autonomous Company 1.0 Control Plane** on a right-sized compute node (e.g., AWS EC2 `t3.medium` / `t3.large` with 4–8 GB RAM, or separate App + Managed PostgreSQL/RDS) with Docker Compose, TLS reverse proxy (Caddy/Nginx), and automated encrypted S3 backups.
3. **Horizontal Worker Scaling Later:** When workload grows beyond 5–10 concurrent agent tasks, spin up additional `worker` containers pointing to the same Redis and PostgreSQL instances without changing application code.
