# User & Operator Training Guide — RKS AI Automation OS

**Audience:** Founder (`H01`), Department Heads (`H02`–`H10`), Operations Staff, and New Team Members  
**Company:** RKS Global AI Consulting Pvt. Ltd.  
**Product:** RKS AI Automation OS (`100` Specialized AI Agents • `10` Supervisory Seats • `INR 50,000` Monthly Hard Ceiling)

---

## 1. Quick Start Overview

RKS AI Automation OS is an **AI-operated Company Operating System** where **100 specialized AI agents** prepare research, leads, proposals, quotations, code, reports, invoices, job descriptions, and support drafts—while **human supervisors (`H01`–`H10`)** retain final approval authority over critical business actions.

### How to Access Locally
- **Command Center UI:** `http://127.0.0.1:3000/`
- **Backend API & Swagger Docs:** `http://127.0.0.1:8000/docs`
- **First-Time Login:** Click **"First-time setup? Bootstrap Founder (H01)"** on the sign-in screen to initialize the Founder account (`ramakant@rksglobalai.com`) and assign supervisory seat `H01`.

---

## 2. How the Navigation Is Organized (Enterprise Divisions & Top Submenu Tabs)

The Command Center is structured into clean **Business Divisions** on the left menu and **1, 2, 3... Submenu Tabs** across the top of each division:

### Division 1 — Executive Command
1. **Executive Dashboard:** Live business KPIs (agents active, tasks running/failed, leads, quotes, monthly spend) + **AI CEO (`MGT-001`) Objective Dispatcher** to assign company-wide goals.
2. **Approval Inbox:** Central Human-in-the-Loop (`HITL`) approval queue. AI drafts wait here (`pending`) until a human approves or rejects them.

### Division 2 — Marketing, Pre-Sales & CRM
1. **Marketing & Demand Gen (Start Here):** Create LinkedIn, Instagram, SEO, and Blog campaigns (`HITL`-gated) + integrate with **RKS AI Media Studio 2.0** to generate inbound & outbound demand.
2. **Sales & Lead CRM:** End-to-end **Sales-to-Quotation Pipeline (`WF01`–`WF08`)** + **Onboard Client (`WF09`)** button converting won leads directly into Customers, Delivery Projects, and Onboarding Tickets.
3. **Technical Proposals:** Review pre-sales solution architecture proposals linked to human approvals.
4. **Quotations & Commercials:** Manage `INR / USD / GBP` rate cards, version revisions (`v1 -> v2`), downloadable PDFs, and approved outreach execution.

### Division 3 — Delivery & Engineering
1. **Software Engineering:** Create and track engineering projects (`DEV` agents + AI CEO routing).
2. **Data, Fabric & BI:** Manage Microsoft Fabric, Power BI, SQL, ETL/ELT, and SSRS migration projects (`DAT` agents + service catalog).
3. **Task Operations:** Monitor live persisted agent task queues, cancellations, and restart recovery.
4. **Workflow Automation:** Inspect `WF01`–`WF15` (LangGraph + n8n definitions) and trigger scheduler ticks or event dispatches.

### Division 4 — Client Support & Service
1. **Client Support & SLA:** Log support tickets (`email` / `whatsapp`), auto-classify severity (`SUP-005`), search Knowledge Base, and prepare replies gated by human approval.
2. **Enterprise Knowledge Base:** Ingest internal SOPs/docs cleanly (with prompt-injection sanitization) and run semantic vector search across chunks.

### Division 5 — Finance, Billing & GST
1. **Invoicing, AR & GST:**
   - **Tab 1 — Invoices & Billing:** Prepare client GST invoices (`FIN-002` + `H08`/`H01` verification) and trigger **Payment Follow-up (`WF12`)** reminders gated by human approval.
   - **Tab 2 — GST Return Filing Calendar (`GSTR-1 / 3B / 9`):** Track due dates, run overdue escalation checks (`H08` & `H01`), and mark returns verified only after human confirmation + ARN/document reference *(the system never auto-submits GST returns)*.
2. **Budget & FinOps Control:** Real-time ledger of reserved/settled spend against daily (`₹2,500`) and monthly (`₹50,000` hard cap) limits.

### Division 6 — HR & Workforce Ops (RMG)
1. **Talent, JDs & Offers:**
   - **Tab 1 — Candidate Screening:** Screen applicant resumes safely (untrusted content isolated from system prompts) with `HR-004`.
   - **Tab 2 — Job Descriptions (All Depts):** Create & edit hiring job descriptions across any department (`DEV`, `DAT`, `SAL`, `HR`, `OPS`, etc.), gated by HR (`H10`) approval before publishing.
   - **Tab 3 — Offer Letters (`H01`/`H10` Only):** Restricted HR/Founder workspace with immutable version snapshots (`adm_offer_letter_versions`) and mandatory approval before issuance.
2. **Practice Units (10 Departments):** View all 10 departments, assigned human seat, budget caps, and **Pause / Resume Kill Switches**.
3. **AI Workforce Directory (100):** Filter all **100 specialized agents** across departments (`10 always_on`, `25 scheduled`, `50 on_demand`, `15 event_triggered`).
4. **Agent Governance & Profiles:** Inspect any agent's system instructions, JSON schemas, allowed tools, recent runs, and per-agent pause control.

### Division 7 — Strategy, R&D & Corp Admin
1. **Market Research, R&D & OPC:** Review `RND` research agents and the separate **OPC Conversion Corporate Legal Checklist** (`MCA`, `GST`, `PAN`, `DPIIT`—never triggers unapproved legal changes).
2. **Corporate Admin & Comms (`ADM`):**
   - **1. Overview & Approvals:** Live profile/WhatsApp/task metrics + shortcuts to Finance GST & HR Offer workflows.
   - **2. Company Intro Writer:** Generate `short`, `detailed`, `proposal`, `email`, `website`, or `presentation` profiles using verified RKS Global AI facts and export `.md`.
   - **3. Official WhatsApp Writer (`EN / HI`):** Draft English & Hindi WhatsApp responses (`customer`, `employee`, `vendor`, `partner`) with tone selection, blocked from sending until approved in HITL.
   - **4. Admin Tasks & Show More:** Extensible corporate task registry (`adm_task_registry`).

### Division 8 — Enterprise IT & Security
1. **AI Model Router:** Shows configured providers (`Deterministic ₹0`, `Gemini`, `OpenAI`, `DeepSeek`, `Ollama`) and live token/cost usage logs.
2. **Enterprise Integrations:** Live health probes (`n8n`, `RKS AI Media Studio 2.0`, `WhatsApp`, `SMTP`, `GitHub`, `S3`, etc.) reporting honest configuration status.
3. **Security, Risk & Audit:** Append-only audit logs (`audit_logs`) and cost/prompt-injection/auth anomaly incidents (`incidents`).
4. **SRE & System Health:** Database status, Redis/DB queue mode, queue depth, worker concurrency (`default = 5`), scheduler tick, and crash recovery.
5. **Organization & Settings:** Team & seat assignment (`actual employees` vs `H01`–`H10` supervisory seats), delegation, RKS AI Products list, and **Global Emergency Stop Kill Switch**.

### Division 9 — Academy & Training
1. **Interactive Training:** 5-tab onboarding tour covering Quick Start, IT Lifecycle Workflows, 100-Agent Architecture, Safety/Budget Rules, and Local vs. AWS Operations *(plus a top-header **10-Step Back** button and **Refresh** status confirmation across every screen)*.
2. **Official Training Manual:** Live viewer & `.md`/PDF export for `docs/TRAINING_GUIDE.md`.

---

## 3. Core Rules Every Operator Should Know

1. **Human Approval Cannot Be Bypassed:** External emails, WhatsApp messages, social posts, client proposals, quotations, discounts, contracts, GST/statutory filings, job publishing, offer letters, and production deploys are enforced at the **backend** (`403` if unapproved).
2. **Strict Monthly Budget Guardrails (`INR 50,000` Hard Cap):**
   - `₹25,000` — Warning threshold
   - `₹35,000` — Non-essential AI consumption review
   - `₹42,500` — Explicit Founder (`H01`) override required
   - `₹50,000` — **Absolute hard stop** enforced atomically per transaction (`SELECT FOR UPDATE` + asyncio lock)
3. **Local Mode Today, AWS When Needed:** Running locally on Windows uses SQLite WAL + in-process async queue fallback + ₹0 deterministic execution by default. Move to AWS EC2 (`t3.medium`/`t3.large`) + Docker Compose (`PostgreSQL + pgvector` + `Redis`) only when you want 24/7 cloud uptime, public client webhooks, or multi-user remote team access.
