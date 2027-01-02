# User & Operator Training Guide — RKS AI Automation OS

**Audience:** Founder / Admin (`H01`), Vice Presidents (`VP`), HR Managers (`H10`), Department Leads (`H02`–`H09`), Delivery Specialists, and Onboarding Freshers  
**Company:** RKS Global AI Consulting Pvt. Ltd. *(MNC Enterprise IT Services + GenAI/Agentic AI Training & Implementation)*  
**Core Business Niches:**
1. **Data Engineering & Modernization** *(Microsoft Fabric, Azure Data Factory, Databricks & PySpark, SQL Server, ETL/ELT, ERP/CRM/HRMS integration)*
2. **Business Intelligence & Analytics** *(Power BI dashboards, SSRS-to-Power BI migration, enterprise KPI reporting)*
3. **AI Solutions & Automation** *(Enterprise chatbots & private RAG, document intelligence, n8n workflows & AI agents)*
4. **Custom Software & SaaS Development** *(Enterprise portals, multi-tenant SaaS platforms, AI business systems)*
5. **Hands-On GenAI & Agentic AI Training + Implementation** *(For business owners, startup founders, IT professionals & corporate teams)*  
**Platform:** RKS AI Automation OS (`100` Specialized AI Agents • `10` Supervisory Seats • ENV/Secrets Configurable Budget Governance + `H01` Kill-Switch)

---

## 1. Quick Start & Local Access (Step-by-Step)

- **Command Center Web UI:** `http://127.0.0.1:3000/`
- **Backend API & Swagger Docs:** `http://127.0.0.1:8000/docs`
- **Session Validity:** Signed-in sessions last **`480` minutes (8 hours)** cleanly across refreshes; if a token expires (`401`), the app automatically returns you to the **Sign In** screen cleanly.

### Step-by-Step 1 — First-Time Founder Initialization & Daily Sign-In
1. Open `http://127.0.0.1:3000/` in Chrome.
2. **Only on first setup (when 0 users exist):** Click **"First-time setup? Bootstrap Founder (H01)"**, enter Founder Name (`Ramakant Singh`), Email (`ramakant@rksglobalai.com`), and Password (min `10` characters), then click **Bootstrap Founder (H01) & Enter**.
3. **Daily Sign-In (Multi-User):** Enter either your **Assigned User ID** (e.g., `vp.arjun`, `hr.meera`, `emp.rohit`) OR your **Work Email**, enter your Password, and click **Sign In to Command Center**.
4. **Navigation Tips:**
   - Top header **`← Back (N)`** moves backwards up to **10 steps** through previous screens.
   - Top header **`Refresh`** reloads live database telemetry across all divisions.
   - Top header **`@username • role (DEPT)`** pill jumps directly to **My Profile & Password Reset**.

---

## 2. Multi-User Logins, Password Reset, Profile & Promotion/Demotion Hierarchy (Step-by-Step)

Every employee receives their own login credential and workspace profile aligned to their assigned role:
**Hierarchy:** `Admin / Founder (Rank 100)` → `Vice President / VP (Rank 80)` → `HR Manager (Rank 70)` → `Manager (50)` → `Pod Lead (40)` → `Specialist (30)` → `Fresher (20)` → `Intern (10)`.

### Step-by-Step 2A — Creating a New Employee Login (Admin, VP, or HR)
1. Go to **Division 8 (`Enterprise IT & Security`) → `5. Organization & Settings`** *(or **Division 6 → `1. Talent, JDs & Offers` → `5. Logins, Roles & Promotions`**)*.
2. Under **Assign New Employee Login**, enter:
   - **Full Name**
   - **Assigned User ID** (e.g., `emp.anita` or `RKS-EMP-005`)
   - **Work Email** & **Initial Temporary Password** (min `10` characters)
   - **Assigned Role** (`vp`, `hr`, `manager`, `lead`, `specialist`, `fresher`, `intern` — dropdown automatically enforces authority limits so HR cannot create VP/Admin and VP cannot create Admin)
   - **Department (`SAL`, `MKT`, `DEV`, `DAT`, `FIN`, `HR`, `SUP`, `RND`, `OPS`, `MGT`)**, **Job Title**, **Experience Band**, and optional **Supervisory Seat (`H02`–`H10`)**.
3. Keep **"Force password reset + profile completion on first login"** checked.
4. Click **Assign User ID, Password & Profile** and share the **User ID + Temporary Password** with the employee.

### Step-by-Step 2B — Employee First Login, Password Reset & Profile Explanation
1. Employee logs in at `http://127.0.0.1:3000/` using their assigned **User ID** and **Temporary Password**.
2. The screen automatically opens **Reset Your Password & Explain Your Profile**:
   - Enter **Current Temporary Password**, **New Personal Password** (`10+` chars), and confirm it.
   - Write a clear **Profile Summary** (background, domain focus, agreed responsibilities) and **Skills** (comma-separated).
3. Click **Save Password & Profile → Start Work**. The employee immediately lands on the modules assigned to their **Role & Department** (e.g., `SAL` lands on `Sales & Lead CRM`; `DEV` lands on `Software Engineering`).
4. Any logged-in employee can voluntarily change their password or refine their profile explanation anytime via the top-bar `@username` pill (`Settings`).

### Step-by-Step 2C — Promoting or Demoting a Team Member (Admin, VP, or HR)
1. Open **Registered Team Logins & Profiles** inside **Settings** or **HR Tab 5**.
2. Click **Promote / Demote / Profile** on any subordinate user below your rank (`Admin` can adjust anyone except primary Founder; `VP` can promote/demote `HR` and below; `HR` can promote/demote `Manager`, `Lead`, `Specialist`, `Fresher`, and `Intern`).
3. Choose the **New Role**, updated **Department**, **Job Title**, optional **Supervisory Seat**, and enter a mandatory **Reason** (e.g., *"Promoted to Data Pod Lead after Fabric delivery"*).
4. Click **↑ Confirm Promotion** or **↓ Confirm Demotion**.
   - Note: Self-promotion and unauthorized escalation are blocked at the backend (`403 Forbidden`), and every transition is recorded permanently in **Promotion, Demotion & Role Audit Log** + employee `Notification`.

---

## 3. Automated 10–15 Day Staffing Demand & Auto-Generated 15-Day Training Manuals (Step-by-Step)

1. Go to **Division 6 (`HR & Workforce Ops`) → `1. Talent, JDs & Offers` → `1. AI Staffing & 10-15d Training`**.
2. Review the live breakdown: **Freshers (`0–1 yr`)**, **2-Year Specialists (`2 yr`)**, and **5–10 Year Pod Leads (`5–10 yr`)**, including **Where Utilized**, **Required Skills**, and **AI Agents Supervised**.
3. Click **Run Automated Staffing Check & Notify H01** (runs `POST /api/v1/enterprise/workforce-plan/auto-cycle`):
   - Automatically dispatches a **10–15 Day Hiring Alert** to Founder (`H01`), drafts a `JobOpening` + `jd_publish` HITL approval (`HR-002`), and generates a role-customized **15-Day Onboarding & Training Manual (`.md`)**.
4. To prepare a manual for any specific upcoming hire, select the Role (`FRESH-SAL-0Y`, `MID-DAT-2Y`, `LEAD-DEV-5Y`, etc.), enter **Hire / Cohort Name** & **Headcount**, click **Notify H01 & Create Training Doc**, and click **Download Training Manual (`.md`)**.

---

## 4. Global Market & Product Launch Research Studio (`RND-008 → H01`) (Step-by-Step)

`RND-008` (**Global Market & Product Research Agent**) reports directly to **Executive Director / Founder (`H01`)** and `MGT-001`.

1. Go to **Division 7 (`Strategy, R&D & Corp Admin`) → `1. Market Research, R&D & OPC`**.
2. **Option A — World-Market Radar Scan:** Click **Run World-Market Radar Scan (`RND-008`)** to evaluate high-demand SaaS & AI Agent markets (e.g., *Enterprise AI Voice & Multi-Calling SaaS*, *Microsoft Fabric & Power BI Migration Copilot*, *WhatsApp + AI SMB CRM*, *Astro AI SaaS*).
3. **Option B — Custom Product / Niche Idea:** Click any quick-preset chip (such as *Algo Trading Strategy Copilot* or *AI Companion*) or type your own custom product idea, choose **Max Launch Budget** (`₹50K`–`₹5L`), and click **Research Investment, Revenue & Growth (`RND-008`)**.
4. Inspect each report's **Demand Score (`0–100`)**, **Budget Fit verdict**, **Investment Breakdown (MVP + Monthly Infra + GTM)**, **Month 3 / 6 / 12 Scenario MRR**, **How to Grow Playbook**, and **Risk / Regulatory Gates** (e.g., SEBI/compliance gates for Algo Trading).
5. **Executive Director (`H01` / `Admin` / `VP`) Decision:** Click **Approve MVP Product Track** *(registers a draft `PROD-...` entry + queues an `H01` HITL Approval before spending development capital)*, **Hold & Monitor**, or **Reject**.

---

## 5. Core End-to-End Business Workflows & AWS Staging POC Closed Loop (Step-by-Step)

### 4-Layer Operating Stack & Closed-Loop Architecture
1. **Layer 1 — Command Center UI (`Next.js :3000`):** Dashboard, CRM, Proposals, Quotations (`%PDF-1.4`), Approval Inbox, Finance & GST, HR Workspace, and Training.
2. **Layer 2 — FastAPI Control Plane (`:8000`):** JWT authentication, `Admin → VP → HR` RBAC hierarchy, tenant isolation, and `403` backend HITL enforcement.
3. **Layer 3 — Orchestration & AI Agents (`LangGraph`):** Bounded **Think–Act–Observe** loops with deterministic fallback routing (`₹0.00` offline safe).
4. **Layer 4 — Database, Audit & Cost Ledger:** PostgreSQL `pgvector` (or SQLite in local dev), Redis queue (with DB fallback), immutable `AuditLog`, and atomic `CostLedger`.

### Minimum Closed-Loop POC Agents (`POC_ALLOWLIST_ENABLED=true`)
Instead of running all `100` agents continuously (no fixed 50-agent requirement), AWS Staging starts cleanly with the **5 core closed-loop agents** while all other agents stay paused:
- **`MGT-001` (AI CEO):** Decomposes missions and orchestrates active POC agents.
- **`SAL-002` (Lead Discovery):** Discovers and registers global ICP prospects (India `INR`, UAE `AED/USD`, US `USD`).
- **`SAL-006` (Qualification):** Evaluates prospect fit and computes ICP score (`>= 70` qualified).
- **`SAL-011` (Proposal & Quotation Draft):** Drafts proposals and commercial quotations (`%PDF-1.4`), gated by **HITL Approval (`H03` Sales / `H01` Founder)** before external dispatch.
- **`FIN-002` (Invoice Preparation):** Generates draft GST/tax invoices linked to quotations, gated by **HITL Verification (`H08` Finance / `H01` Founder)** before issuance.
- **Optional 6th Agent — `SUP-002` (Customer Query Agent):** Activate ONLY if support-ticket routing is enabled (`POC_ENABLE_SUPPORT_ROUTING=true`). Remaining **`94–95` agents stay paused** to isolate logs and control spend.

### Workflow A — Marketing First → Lead CRM → Proposal → Quotation PDF → Client Onboarding
1. **Division 2 → `1. Marketing & Demand Gen`:** Run the **₹0 Deterministic SEO/AEO Site Audit** (`rksglobal.co.in`), select a marketing skill framework, generate a multi-shot **RKS AI Media Studio 2.0** storyboard, or submit a campaign draft (held in Approval Inbox until approved).
2. **Division 2 → `2. Sales & Lead CRM`:** Enter Prospect Company, Contact Name & Corporate Email and click **Run Sales-to-Quotation Pipeline (`WF01`–`WF08`)** using region-aware commercial profiles (India GST `18%`, UAE VAT `5%` / TRN, US `USD` / W-8BEN-E).
3. **Division 2 → `4. Quotations & Commercials`:** Review commercial breakdown, download branded **Quotation PDF**, approve the commercial quote in **Division 1 → `2. Approval Inbox` (`H03`/`H01`)**, and then click **Execute Approved Outreach** *(note: unconfigured SMTP/WhatsApp stays in `standby`/`unconfigured` mode and never simulates external sends)*.
4. Once won, click **Onboard Client (`WF09`)** on the lead card to create Customer, Delivery Project (`DEV`/`DAT`), and Welcome Ticket automatically.

### Workflow B — Delivery, Peer Training, FinOps Governance & Hiring-to-Onboarding
1. **Division 1 → `1. Executive Dashboard`:**
   - Dispatch natural-language business goals to **AI CEO (`MGT-001`)**.
   - Use **Dynamic Startup Scaling Model** & **Autonomous Agent-to-Agent Peer Training Engine** (`Run Peer-Training Cycle`) so Director agents upgrade trainee cohorts safely at `₹0.00` deterministic cost while preserving tool allowlists and HITL gates.
2. **Division 3 (`Delivery & Engineering`):** Track Software (`DEV`) and Data/Fabric/BI (`DAT`) delivery milestones (`WF10`) and run `WF01`–`WF15` workflows.
3. **Division 4 (`Client Support & Service`):** Upload `.pdf / .docx / .txt / .md` files safely into **Enterprise Knowledge Base** (secret-redacted + prompt-injection isolated) and triage support tickets (`WF13`, via `SUP-002` when enabled in POC).
4. **Division 5 (`Finance, Billing & GST`):** Prepare GST invoice drafts (`FIN-002`), trigger AR Payment Follow-ups (`WF12`), verify `GSTR-1 / 3B / 9` deadlines with human ARN confirmation *(never auto-submits GST returns)*, and review immutable `AuditLog` + `CostLedger` entries.
5. **Division 6 (`Hiring → Scorecard → Panel Decision → Offer → Onboarding`):** Capture structured Interview Scorecards, require **HITL Human Panel Approval (`403` blocked until approved)**, issue Versioned Offer Letters (`H10`/`H01`), and onboard directly into employee login accounts.

### AWS Staging Pre-Flight Checklist & 4-Day POC Execution Plan
- **Pre-Flight Checklist:** Keep existing `t3.micro` and live n8n untouched; use an isolated staging host with `.env.staging.poc.example`; inject `JWT_SECRET_KEY`, `CSRF_SECRET_KEY`, PostgreSQL, Redis, and budget limits via ENV / AWS Secrets Manager; set `POC_ALLOWLIST_ENABLED=true`; leave SMTP/WhatsApp/`n8n`/Media Studio keys empty during dry-run (`standby` / `unconfigured`); verify `/health`, `/ready`, `/metrics`, and `H01` emergency stop return `200 OK`.
- **Day 1 — Setup & Login:** Deploy isolated staging stack and onboard team seats (`H01` holds unassigned seats initially and delegates `H02–H10` progressively).
- **Day 2 — Dry-Run Lead Loop:** Run 5 global test leads across India, UAE, and US commercial profiles using deterministic fallback first.
- **Day 3 — HITL & Draft Billing:** Verify `403` blocks before approval on quotations/outreach, `FIN-002` GST invoice drafts, and `CostLedger` / `AuditLog` entries.
- **Day 4 — Audit, Kill-Switch & Sign-Off:** Run the `H01` emergency-stop drill, verify 2-minute rollback readiness (Git tag + PostgreSQL backup), and unlock live LLM API keys only after Day 4 Founder sign-off.

---

## 6. Rolling Next 15-Day Execution Blueprint (Always 15 Days in Advance)

Always maintain this **rolling 15-day operating cadence** anchored from **Tomorrow (`Day +1`) through `Day +15`** *(also computed live against your real DB state inside **Division 9 → Interactive Training → Tab `6. Next 15-Day Plan (Always Ahead)`**)*:

| Horizon Window | Priority Owner | Exact Advance Actions Checklist | Command Center Module |
|---|---|---|---|
| **Days 1–3** | Admin (`H01`), VP, HR (`H10`) | Assign User IDs & temporary passwords for active Pod Leads/Freshers; clear all `pending` items in **Approval Inbox**; run `MGT-001` **Peer-Training Cycle** (`₹0.00` cost) so Wave-1 agents carry updated SOPs. | `Settings` • `Approvals` • `Executive` |
| **Days 4–6** | `MKT-001`, `SAL-001` (`H03`/`H04`) | Execute **₹0 SEO/AEO Audit**; draft 2 LinkedIn/Reels campaigns (`Media Studio`); run **Sales-to-Quotation Pipeline (`WF01`–`WF08`)** for target India/USA/UK Enterprise AI & Fabric prospects; generate Quotation PDFs. | `Marketing` • `Sales CRM` • `Quotations` |
| **Days 7–9** | HR (`H10`), VP, Founder (`H01`) | Run **Automated Staffing Demand Check (`10–15d`)** so HR gets exact headcount (`0–1y` / `2y` / `5–10y`), skills & **15-Day Training Manuals (`.md`)** well ahead of next month's onboarding batch; review JDs & Offer Letters. | `HR → Tab 1` • `JDs` • `Offers` |
| **Days 10–12** | `DEV`/`DAT` Leads (`H06`/`H07`), `RND-008` | Onboard won clients (`WF09`), review QA milestones (`WF10`), and run **`RND-008` Global Market Radar** to evaluate budget-fit SaaS MVP tracks (Voice AI, Fabric BI Copilot, WhatsApp CRM) for Executive Director (`H01`) GO/HOLD decision. | `Dev` • `Data/BI` • `Research (RND-008)` |
| **Days 13–15** | Finance (`H08`), `MGT-008`, Admin (`H01`) | Prepare GST invoices + `WF12` payment reminders, verify `GSTR-1/3B` calendar with manual ARN confirmation, audit `₹50K` spend & `AuditLog` security trail, verify DB backup, and **roll forward the next Days 16–30 plan**. | `Finance & GST` • `Cost` • `Audit & Health` |

---

## 7. Non-Negotiable Security & Operating Guardrails

1. **Zero Bypass on Human Approvals:** External emails, WhatsApp outbound messages, social publishing, proposals, quotations, discounts, contracts, GST filings, JD publishing, offer letters, product MVP launch spend, and production deployments require explicit human sign-off (`403` enforced in backend).
2. **ENV/Secrets Configurable Monthly Budget Controls + Kill-Switch:** Monthly limits (`MONTHLY_BUDGET_HARD_LIMIT_INR`, `MONTHLY_AI_API_LIMIT_INR`, warning/review/approval tiers, and daily caps) are configurable via ENV / AWS Secrets Manager rather than an unchangeable hard freeze (`BUDGET_HARD_FREEZE_ENABLED=false` emits `H01` Spend Alerts, `Incident`, and `AuditLog` events while `POST /api/v1/system/emergency-stop` halts paid AI execution immediately; setting `true` enforces strict atomic hard blocking).
3. **Excluded Separate Projects:** `Real Estate AI Agent-2`, `TelegramView`, and `Telegram` remain strictly excluded and unmodified. **RKS AI Media Studio 2.0** remains independent and is called only via REST API adapter.
