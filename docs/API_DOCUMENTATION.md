# API Documentation — RKS AI Automation OS (v1.0)

**Base URL:** `http://127.0.0.1:8000` (OpenAPI Swagger UI at `/docs`, ReDoc at `/redoc`)  
**Authentication:** Bearer JWT (`Authorization: Bearer <token>`) or HttpOnly Cookie (`rks_access_token` + `X-CSRF-Token` on mutations).

## Endpoints Summary

| Domain | Endpoints | Auth / Permission |
| :--- | :--- | :--- |
| **Health & Metrics** | `GET /health`, `GET /ready`, `GET /metrics` (Prometheus) | Public |
| **Auth & Human Org** | `POST /api/v1/auth/bootstrap-founder`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `GET /api/v1/auth/organization`, `POST /api/v1/auth/users`, `POST /api/v1/auth/seats/assign`, `POST /api/v1/auth/seats/delegate` | `users:manage` / `dashboard:read` |
| **Departments & Agents** | `GET /api/v1/departments`, `POST /api/v1/departments/{code}/pause`, `GET /api/v1/agents`, `GET /api/v1/agents/{code}`, `POST /api/v1/agents/{code}/pause` | `agents:read`, `agents:manage`, `emergency:stop` |
| **AI CEO & Orchestration** | `POST /api/v1/ceo/objectives`, `GET /api/v1/tasks`, `POST /api/v1/tasks/{id}/cancel`, `POST /api/v1/tasks/recover`, `GET /api/v1/workflows`, `POST /api/v1/workflows/sales-to-quotation`, `POST /api/v1/workflows/sales-to-quotation/{id}/execute-approved`, `POST /api/v1/scheduler/tick`, `POST /api/v1/events/emit`, `GET /api/v1/system/health` | `tasks:create`, `tasks:read`, `agents:manage`, `approvals:decide` |
| **Approval Inbox (HITL)** | `GET /api/v1/approvals`, `POST /api/v1/approvals/{id}/decide`, `GET /api/v1/approvals/{id}/history` | `approvals:read`, `approvals:decide` |
| **CRM, Quotations & Catalog** | `GET /api/v1/crm/leads`, `GET /api/v1/customers`, `POST /api/v1/workflows/client-onboarding`, `GET /api/v1/proposals`, `GET /api/v1/quotations`, `POST /api/v1/quotations`, `GET /api/v1/quotations/{id}/versions`, `POST /api/v1/quotations/{id}/revise`, `GET /api/v1/quotations/{id}/pdf`, `GET /api/v1/catalog` | `dashboard:read`, `tasks:create` |
| **Departments, Products & OPC** | `GET/POST /api/v1/projects`, `GET /api/v1/campaigns`, `POST /api/v1/workflows/marketing-content`, `POST /api/v1/workflows/recruitment`, `GET /api/v1/products`, `GET /api/v1/opc-compliance`, `GET /api/v1/support/tickets`, `POST /api/v1/support/tickets`, `GET /api/v1/finance/invoices`, `POST /api/v1/finance/invoices`, `GET /api/v1/hr/overview`, `POST /api/v1/knowledge/ingest`, `GET /api/v1/knowledge/search`, `GET /api/v1/reports/executive-digest` | `dashboard:read`, `tasks:create` |
| **Governance & Telemetry** | `GET /api/v1/dashboard/executive`, `GET /api/v1/budget/status`, `GET /api/v1/budget/ledger`, `POST /api/v1/budget/override`, `POST /api/v1/system/emergency-stop`, `GET /api/v1/models/providers`, `GET /api/v1/models/usage`, `GET /api/v1/integrations`, `POST /api/v1/integrations/{code}/health`, `GET /api/v1/integrations/media-studio/status`, `GET /api/v1/audit/logs`, `GET /api/v1/incidents` | `budget:read`, `H01` seat, `audit:read` |
