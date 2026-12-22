# Command Center Module Inventory (25 Business Modules + 2 Training Portals)

The Command Center UI ([page.tsx](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/frontend/src/app/page.tsx), [api.ts](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/frontend/src/lib/api.ts)) preserves all **25 canonical business modules** (`1`–`25`) alongside the interactive Academy & Training Manual (`26`–`27`), organized across **9 domain workflow divisions**.

| # | Module ID | Canonical Name | Division (Top-Tab Navigation) | Primary Backend APIs & Capabilities |
| :-: | :--- | :--- | :--- | :--- |
| **1** | `executive` | **Executive Dashboard** | `1. Executive Command` | `/api/v1/dashboard/executive`, `/revenue/command-center`, `/enterprise/missions`, `/enterprise/execution-plan` (AI CEO dispatch, ₹50Cr Command Center, 30-Day Roadmap) |
| **2** | `workforce` | **AI Workforce** | `6. HR & Workforce Ops (RMG)` | `/api/v1/agents`, `/enterprise/performance` (100 agents status, real execution/cost performance metrics) |
| **3** | `departments` | **Departments** | `6. HR & Workforce Ops (RMG)` | `/api/v1/departments`, `/departments/{code}/pause` (10 practice units, monthly AI caps, dept kill switches) |
| **4** | `agents` | **Agent Registry** | `6. HR & Workforce Ops (RMG)` | `/api/v1/agents/{code}`, `/agents/{code}/pause`, `/enterprise/skills` (Instructions, schemas, tools, 12-domain skills) |
| **5** | `tasks` | **Task Management** | `3. Delivery & Engineering` | `/api/v1/tasks`, `/tasks/{id}/cancel`, `/tasks/recover`, `/enterprise/missions/*` (Queue, retry, DLQ recovery) |
| **6** | `workflows` | **Workflow Automation** | `3. Delivery & Engineering` | `/api/v1/workflows`, `/scheduler/tick`, `/events/emit` (`WF01`–`WF15`, croniter tick, event dispatch) |
| **7** | `approvals` | **Approval Inbox** | `1. Executive Command` | `/api/v1/approvals`, `/approvals/{id}/decide`, `/approvals/{id}/history` (HITL sign-off inbox & audit history) |
| **8** | `sales` | **Sales CRM** | `2. Marketing, Pre-Sales & CRM` | `/api/v1/crm/leads`, `/workflows/sales-to-quotation`, `/revenue/contracts*` (Lead pipeline, contracts w/ FY1 cap) |
| **9** | `marketing` | **Marketing** | `2. Marketing, Pre-Sales & CRM` | `/api/v1/campaigns`, `/workflows/marketing-content`, `/integrations/media-studio/status` |
| **10** | `dev` | **Software Development** | `3. Delivery & Engineering` | `/api/v1/projects`, `/enterprise/projects/{id}/milestones`, `/enterprise/milestones/{id}/qa-accept` |
| **11** | `databi` | **Data Engineering & BI** | `3. Delivery & Engineering` | `/api/v1/projects` (SQL/Fabric/Power BI/SSRS), Delivery QA milestone gates |
| **12** | `support` | **Customer Support** | `4. Client Support & Service` | `/api/v1/support/tickets`, `/customers`, `/workflows/client-onboarding`, `/enterprise/customer-success` (Health, SLA, MRR) |
| **13** | `finance` | **Finance** | `5. Finance, Billing & GST` | `/api/v1/finance/invoices*` (Create GST invoice, HITL verify-and-issue, record payment, `WF12` AR follow-up, GST calendar) |
| **14** | `hr` | **HR** | `6. HR & Workforce Ops (RMG)` | `/api/v1/hr/overview`, `/workflows/recruitment`, `/adm/job-descriptions*`, `/adm/offer-letters*` |
| **15** | `research` | **Research** | `7. Strategy, R&D & Corp Admin` | `/api/v1/products`, `/opc-compliance` (`ENG-01..03`, `FITNEX-INC` isolated R&D, OPC legal compliance checklist) |
| **16** | `knowledge` | **Knowledge Management** | `4. Client Support & Service` | `/api/v1/knowledge/*`, `/enterprise/memory*`, `/enterprise/skills` (L1–L4 Memory + 384-d semantic KB search) |
| **17** | `quotations` | **Quotations** | `2. Marketing, Pre-Sales & CRM` | `/api/v1/quotations*`, `/catalog`, `/revenue/offers` (`OFFER-01..05`, INR/USD/GBP FX, v1..N, `%PDF-1.4` download) |
| **18** | `proposals` | **Proposals** | `2. Marketing, Pre-Sales & CRM` | `/api/v1/proposals` (Linked SAL-011 technical proposals & HITL approval status) |
| **19** | `models` | **AI Model Management** | `8. Enterprise IT & Security` | `/api/v1/models/providers`, `/models/usage` (`deterministic`, `ollama`, `gemini`, `deepseek`, `openai`) |
| **20** | `cost` | **Cost Management** | `5. Finance, Billing & GST` | `/api/v1/budget/status`, `/budget/ledger`, `/budget/override` (INR `25k/35k/42.5k/50k` thresholds & CostLedger) |
| **21** | `audit` | **Security & Audit** | `8. Enterprise IT & Security` | `/api/v1/audit/logs`, `/incidents` (Immutable audit trail, security & cost incidents) |
| **22** | `integrations` | **Integrations** | `8. Enterprise IT & Security` | `/api/v1/integrations`, `/integrations/{code}/health` (Real health checks, zero fake connected states) |
| **23** | `health` | **System Health** | `8. Enterprise IT & Security` | `/api/v1/system/health`, `/system/emergency-stop`, `/health`, `/ready`, `/metrics` |
| **24** | `settings` | **Settings** | `8. Enterprise IT & Security` | `/api/v1/auth/organization`, `/auth/users`, `/auth/seats/*` (Employees vs 10 seats, delegation, revocation) |
| **25** | `adm` | **Admin, HR & Corporate Affairs** | `7. Strategy, R&D & Corp Admin` | `/api/v1/adm/*` (`A` Profiles + `.md` export, `B` GST calendar, `C` EN/HI WhatsApp HITL, `D` JDs, `E` Offers, `F` Task Registry) |
| **26** | `training` | *Interactive Training (Addon)* | `9. Academy & Training` | Interactive division map, role workflows, 100-agent breakdown, local commands |
| **27** | `training_doc` | *Official Training Manual (Addon)* | `9. Academy & Training` | `/api/v1/adm/training-guide` (Live rendered + downloadable `docs/TRAINING_GUIDE.md`) |
