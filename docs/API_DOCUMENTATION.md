# API Documentation — RKS AI Automation OS (Control Plane v1.0)

**Interactive OpenAPI / Swagger Docs:** `/docs` (`117` OpenAPI Paths Verified)  
**Frontend Same-Origin Runtime Proxy:** Next.js App Router [route.ts](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/frontend/src/app/api/v1/%5B...path%5D/route.ts) routes `/api/v1/*` at runtime to `BACKEND_INTERNAL_URL`.

---

## 1. Authentication, Seats & Organization (`/api/v1/auth/*`)
| Method & Path | Permission / Seat | Purpose |
| :--- | :--- | :--- |
| `POST /api/v1/auth/bootstrap-founder` | Open when `0` users exist | One-time `H01` Founder initialization |
| `POST /api/v1/auth/login` | Valid credentials | Returns JWT + CSRF + HttpOnly cookie |
| `POST /api/v1/auth/logout` | Any | Clears `rks_access_token` HttpOnly cookie |
| `GET /api/v1/auth/me` | Authenticated | Current user profile, seats & permissions |
| `GET /api/v1/auth/organization` | `dashboard:read` | Actual employee headcount vs 10 seats (`H01`–`H10`) |
| `POST /api/v1/auth/users` | `users:manage` | Create employee and assign seats |
| `POST /api/v1/auth/seats/assign` | `users:manage` | Assign tenant-verified user to supervisory seat (`audit_logs`) |
| `POST /api/v1/auth/seats/delegate` | `users:manage` | Time-bounded (`valid_until > valid_from`) tenant-verified delegation |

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
| `GET /api/v1/integrations`, `POST /integrations/{code}/health`, `GET /integrations/media-studio/status` | `dashboard:read` / `integrations:manage` | Honest adapter health probes |
| `GET /api/v1/audit/logs`, `GET /incidents` | `audit:read` | Append-only audit & security/DLQ incidents |

## 3. Orchestration, Approvals, Workflows & Commercial Ops
| Method & Path | Purpose |
| :--- | :--- |
| `POST /api/v1/ceo/objectives` | AI CEO (`MGT-001`) LangGraph decomposition & L1–L4 memory context |
| `GET /api/v1/tasks`, `POST /tasks/{id}/cancel`, `POST /tasks/recover` | Queue visibility, cancellation & restart recovery |
| `GET /api/v1/workflows`, `POST /scheduler/tick`, `POST /events/emit`, `GET /system/health` | `WF01`–`WF15`, croniter tick, event dispatch |
| `GET /api/v1/approvals`, `POST /approvals/{id}/decide`, `GET /approvals/{id}/history` | Central HITL queue & decision audit trail |
| `GET /api/v1/crm/leads`, `GET /proposals`, `GET /customers`, `GET /projects`, `POST /projects`, `GET /campaigns` | CRM, proposals, customers, projects & campaigns |
| `GET /api/v1/quotations`, `POST /quotations`, `GET /quotations/{id}/versions`, `POST /quotations/{id}/revise`, `GET /quotations/{id}/pdf` | Multi-currency (INR/USD/GBP), versioned quotations + `%PDF-1.4` |
| `POST /api/v1/workflows/sales-to-quotation`, `POST /workflows/sales-to-quotation/{id}/execute-approved` | Lead → Quotation → Category/Tenant-bound HITL Outreach |
| `POST /api/v1/workflows/client-onboarding`, `marketing-content`, `recruitment` | End-to-end onboarding (`WF09`), marketing (`WF14`) & HR workflows |
| `GET /api/v1/support/tickets`, `POST /support/tickets` | Support classification (`WF13`) & HITL reply gating |
| `GET /api/v1/finance/invoices`, `POST /finance/invoices`, `POST /finance/invoices/{id}/verify-and-issue`, `POST /finance/invoices/{id}/record-payment`, `POST /finance/invoices/{id}/follow-up` | GST invoices, HITL statutory verify (`H01`/`H08`), payment settlement & `WF12` AR follow-up |
| `GET /api/v1/hr/overview`, `GET /catalog`, `GET /products`, `GET /opc-compliance`, `GET /reports/executive-digest` | HR, service catalog/rates, AI products & OPC checklist |
| `POST /api/v1/knowledge/ingest`, `GET /knowledge/search` | 384-d semantic RAG chunks |

## 4. Module 25 ADM (`/api/v1/adm/*` — `17` Paths)
`GET/POST /adm/company-profiles`, `PUT /adm/company-profiles/{id}`, `GET /adm/company-profiles/{id}/export`, `GET /adm/overview`, `GET/POST /adm/gst-reminders`, `POST /adm/gst-reminders/check-escalations`, `POST /adm/gst-reminders/{id}/verify-filed`, `GET/POST /adm/whatsapp`, `POST /adm/whatsapp/{id}/execute-send` (category+tenant bound), `GET/POST /adm/job-descriptions`, `PUT /adm/job-descriptions/{id}`, `POST /adm/job-descriptions/{id}/publish` (category+tenant bound), `GET/POST /adm/offer-letters`, `POST /adm/offer-letters/{id}/revise`, `POST /adm/offer-letters/{id}/issue` (category+tenant bound), `GET/POST /adm/tasks`, `GET /adm/training-guide`.

## 5. ₹50 Crore Revenue, Missions, Memory, Skills & QA (`/api/v1/revenue/*` & `/enterprise/*` — `19` Paths)
`GET /revenue/command-center`, `PUT /revenue/engines/{code}` (`H01`), `PUT /revenue/assumptions/{engine_code}` (`H01`/`H03`), `GET/POST /revenue/contracts`, `POST /revenue/contracts/{id}/execute-sign` (category+tenant+contract bound), `POST /revenue/contracts/{id}/record-financials` (`FY1 <= cap`, `H01`/`H08`), `GET /revenue/offers` (`OFFER-01..05`), `GET/POST /enterprise/projects/{id}/milestones`, `POST /enterprise/milestones/{id}/qa-accept`, `GET/POST /enterprise/customer-success`, `GET /enterprise/execution-plan`, `PATCH /enterprise/execution-plan/{id}`, `GET/POST /enterprise/missions`, `POST /enterprise/missions/{id}/decide`, `POST /enterprise/missions/recover`, `GET/POST /enterprise/memory`, `POST /enterprise/memory/purge`, `GET /enterprise/skills`, `GET /enterprise/performance`.

## 6. Paperclip Capabilities (`/api/v1/paperclip/*` — `16` Paths)
`POST /paperclip/tasks/{id}/checkout`, `POST /paperclip/tasks/{id}/release`, `POST /paperclip/wakeups/coalesce`, `GET/POST /paperclip/evals/suites`, `POST /paperclip/evals/suites/{id}/run`, `POST /paperclip/evals/agents/{code}/promote`, `POST /paperclip/evals/agents/{code}/rollback`, `GET /paperclip/cli-harness`, `POST /paperclip/cli-harness/run`, `POST /paperclip/cli-harness/{id}/merge-approved`, `GET/POST /paperclip/chats`, `GET/POST /paperclip/chats/{id}/messages`, `POST /paperclip/chats/{id}/handoff`, `GET/POST /paperclip/reviews`, `POST /paperclip/reviews/{id}/resolve`, `GET/PUT /paperclip/tool-gateway`.
