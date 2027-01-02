# API Documentation — RKS AI Automation OS (Control Plane v1.0)

**Interactive OpenAPI / Swagger Docs:** `/docs` (`149` OpenAPI Paths Verified)  
**Frontend Same-Origin Runtime Proxy:** Next.js App Router [route.ts](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/frontend/src/app/api/v1/%5B...path%5D/route.ts) routes `/api/v1/*` at runtime to `BACKEND_INTERNAL_URL`.

---

## 1. Authentication, Multi-User Logins, Profiles & Hierarchy (`/api/v1/auth/*`)
| Method & Path | Permission / Seat | Purpose |
| :--- | :--- | :--- |
| `POST /api/v1/auth/bootstrap-founder` | Open when `0` users exist | One-time `H01` Founder initialization |
| `POST /api/v1/auth/login` | Valid credentials | Accepts `identifier` (User ID) or `email`; returns JWT (`480m`), CSRF & full profile |
| `POST /api/v1/auth/logout` | Any | Clears `rks_access_token` HttpOnly cookie |
| `GET /api/v1/auth/me`, `PUT /me/profile` | Authenticated | Current profile, modules & self-explained bio/skills update |
| `POST /api/v1/auth/reset-password` | Authenticated | Self-service password reset clearing `must_reset_password` |
| `GET /api/v1/auth/organization`, `GET /role-history` | `dashboard:read` | Actual employees vs `10` seats (`H01`–`H10`), role catalog & promotion/demotion logs |
| `POST /api/v1/auth/users` | `users:manage` (`Admin`/`VP`/`HR`) | Assign User ID, initial password, profile, department & seats |
| `POST /api/v1/auth/users/{id}/role-change` | `users:manage` | Rank-guarded Promotion / Demotion / Transfer across `Admin > VP > HR > Staff` |
| `POST /api/v1/auth/users/{id}/reset-password`, `POST /status` | `users:manage` | Issue temp password reset or activate/deactivate subordinate user |
| `POST /api/v1/auth/seats/assign`, `POST /seats/delegate` | `users:manage` | Supervisory seat assignment & time-bounded delegation |

## 2. Executive KPIs, Budget, Models, Audit & Kill Switches
| Method & Path | Permission / Seat | Purpose |
| :--- | :--- | :--- |
| `GET /health`, `GET /ready`, `GET /metrics` | Public | Process health, DB readiness & Prometheus scrape |
| `GET /api/v1/dashboard/executive` | `dashboard:read` | Persisted workforce, CRM pipeline, approvals & spend metrics |
| `GET /api/v1/departments`, `POST /departments/{code}/pause` | `agents:read` / `emergency:stop` | 10 departments & per-department kill switch |
| `GET /api/v1/agents`, `GET /agents/{code}`, `POST /agents/{code}/pause` | `agents:read` / `agents:manage` | 100-agent registry, schemas, tools & pause control |
| `GET /api/v1/budget/status`, `GET /budget/ledger`, `POST /budget/override` | `budget:read` / `H01` | Atomic INR `25k/35k/42.5k/50k` controller |
| `POST /api/v1/system/emergency-stop` | `H01` | Global AI execution kill switch |
| `GET /api/v1/models/providers`, `GET /models/usage` | `dashboard:read` / `budget:read` | Provider readiness & actual token/INR ledger |
| `GET /api/v1/integrations`, `POST /integrations/{code}/health`, `GET /integrations/media-studio/status` | `dashboard:read` / `integrations:manage` | Honest fail-closed adapter health probes (`standby` / `unconfigured` / `degraded` / `healthy`) |
| `GET /api/v1/audit/logs`, `GET /incidents` | `audit:read` | Append-only audit & security/DLQ incidents |

## 3. Orchestration, Approvals, Workflows & Region-Aware Commercial Ops
| Method & Path | Purpose |
| :--- | :--- |
| `POST /api/v1/ceo/objectives` | AI CEO (`MGT-001`) LangGraph decomposition & L1–L4 memory context |
| `GET /api/v1/tasks`, `POST /tasks/{id}/cancel`, `POST /tasks/recover` | Queue visibility, cancellation & restart recovery |
| `GET /api/v1/workflows`, `POST /scheduler/tick`, `POST /events/emit`, `GET /system/health` | `WF01`–`WF15`, croniter tick, event dispatch |
| `GET /api/v1/approvals`, `POST /approvals/{id}/decide`, `GET /approvals/{id}/history` | Central HITL queue & decision audit trail |
| `GET /api/v1/crm/leads`, `GET /proposals`, `GET /customers`, `GET/POST /projects`, `GET /campaigns` | CRM, proposals, customers, projects & campaigns |
| `GET /api/v1/catalog`, `GET /catalog/region-profiles` | Service catalog, rate cards & **India (`INR/GST`), UAE (`AED/USD/VAT+TRN`), US (`USD/MSA+SOW+W-8BEN-E`)** region profiles |
| `GET/POST /api/v1/quotations`, `GET /quotations/{id}/versions`, `POST /quotations/{id}/revise`, `GET /quotations/{id}/pdf` | Multi-currency (`INR/USD/GBP/AED`), region-aware tax/compliance & `%PDF-1.4` |
| `POST /api/v1/workflows/sales-to-quotation`, `POST /workflows/sales-to-quotation/{id}/execute-approved` | Lead → Quotation → HITL Outreach (region daily cap enforced) |
| `POST /api/v1/workflows/client-onboarding`, `marketing-content`, `media-storyboard`, `recruitment` | Onboarding (`WF09`), region-capped Marketing (`WF14`), Media Studio 2.0 storyboard & recruitment screening |
| `GET/POST /api/v1/support/tickets` | Support classification (`WF13`) & HITL reply gating |
| `GET/POST /api/v1/finance/invoices`, `POST /finance/invoices/{id}/verify-and-issue`, `record-payment`, `follow-up` | GST invoices, HITL statutory verify (`H01`/`H08`), payment settlement & `WF12` AR follow-up |
| `GET /api/v1/hr/overview`, `GET /products`, `GET /opc-compliance`, `GET /reports/executive-digest` | HR, AI products & OPC legal compliance |
| `POST /api/v1/knowledge/ingest`, `POST /knowledge/upload`, `GET /knowledge/search` | Sanitized multi-format file upload + 384-d semantic RAG |

## 4. Module 25 ADM & End-to-End Hiring Pipeline (`/api/v1/adm/*`)
- Profiles, GST Calendar & WhatsApp HITL: `GET/POST /adm/company-profiles`, `PUT /adm/company-profiles/{id}`, `GET /adm/company-profiles/{id}/export`, `GET /adm/overview`, `GET/POST /adm/gst-reminders`, `POST /adm/gst-reminders/check-escalations`, `POST /adm/gst-reminders/{id}/verify-filed`, `GET/POST /adm/whatsapp`, `POST /adm/whatsapp/{id}/execute-send` (reports `external_send_blocked` honestly).
- JDs, Hiring Panel, Offers & Onboarding: `GET/POST /adm/job-descriptions`, `PUT /adm/job-descriptions/{id}`, `POST /adm/job-descriptions/{id}/publish`, **`POST /adm/hiring/{candidate_id}/scorecard`**, **`POST /adm/hiring/{candidate_id}/panel-decision`** (`H01`/`H10`), `GET/POST /adm/offer-letters`, `POST /adm/offer-letters/{id}/revise`, `POST /adm/offer-letters/{id}/issue`, **`POST /adm/offer-letters/{id}/onboard`** (`H01`/`H10`), `GET/POST /adm/tasks`, `GET /adm/training-guide`.

## 5. ₹50 Cr Revenue, Missions, Staffing, Research & Growth (`/api/v1/revenue/*`, `/enterprise/*`)
- `GET /revenue/command-center`, `PUT /revenue/engines/{code}`, `PUT /revenue/assumptions/{engine_code}`, `GET/POST /revenue/contracts`, `POST /revenue/contracts/{id}/execute-sign`, `POST /revenue/contracts/{id}/record-financials`, `GET /revenue/offers`.
- `GET/POST /enterprise/projects/{id}/milestones`, `POST /enterprise/milestones/{id}/qa-accept`, `GET/POST /enterprise/customer-success`, `GET/PATCH /enterprise/execution-plan*`, `GET/POST /enterprise/missions*`, `GET/POST /enterprise/memory*`, `GET/POST /enterprise/skills*`, `GET /enterprise/performance`, `GET/POST /enterprise/mcp-servers*`, `GET/POST /enterprise/kernel*`, `POST /enterprise/seo/audit`, `POST /enterprise/signals/prefilter`.
- Growth, Staffing, Plan & Research: `POST /enterprise/growth-model/simulate`, `GET /enterprise/peer-training/status`, `POST /enterprise/peer-training/run`, `GET /enterprise/workforce-plan`, `POST /enterprise/workforce-plan/generate-onboarding`, `POST /enterprise/workforce-plan/auto-cycle`, `GET /enterprise/workforce-plan/training-doc/{memory_id}/download`, `GET /enterprise/next-15-days-plan`, `GET /enterprise/market-research`, `POST /enterprise/market-research/run`, `POST /enterprise/market-research/{report_id}/decide` (`H01`/`VP`/`Admin`).

## 6. Paperclip Capabilities (`/api/v1/paperclip/*` — `16` Paths)
`POST /paperclip/tasks/{id}/checkout`, `POST /paperclip/tasks/{id}/release`, `POST /paperclip/wakeups/coalesce`, `GET/POST /paperclip/evals/suites`, `POST /paperclip/evals/suites/{id}/run`, `POST /paperclip/evals/agents/{code}/promote`, `POST /paperclip/evals/agents/{code}/rollback`, `GET/POST /paperclip/cli-harness*`, `GET/POST /paperclip/chats*`, `POST /paperclip/chats/{id}/handoff`, `GET/POST /paperclip/reviews*`, `GET/PUT /paperclip/tool-gateway`.
