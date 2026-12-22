# RKS Delivery & Finance Workflow Design

**Implementation:** `delivery_milestones`, `client_health_records`, `revenue_contracts`, `invoices`, `expenses`, `cost_ledger`, `adm_gst_reminders`.

## 1. Delivery Management (`DEV` / `DAT` / `SUP`)
- Projects map directly from client onboarding (`WF09`) or `10. Software Engineering` / `11. Data, Fabric & BI`.
- `POST /api/v1/enterprise/projects/{id}/milestones` tracks milestone vs. `change_request` scope, budget vs. actual cost, owner (`H06`/`DEV-001`), and SLA status.
- `POST /api/v1/enterprise/milestones/{id}/qa-accept` enforces `tests_passed >= 1` QA evidence before recording traceable customer acceptance.
- `production_deploy` remains gated by mandatory HITL approval (`H06`/`H01`).

## 2. Finance, Billing, GST & Collections (`FIN`)
- Separates invoice drafts (`WF11`), AR payment follow-ups (`WF12`), multi-year prorated contract revenue recognition, cash collections, and monthly expenses.
- **GST Return Calendar (`GSTR-1 / 3B / 9`)** lives cleanly inside Finance (`Invoicing, AR & GST`) with automated escalation to `H08` & `H01` and strict human verification with ARN reference (never auto-submitted).
- Application AI budget (`₹20k` AI cap / `₹50k` hard ceiling) remains isolated from broader company operating budgets (`₹1–2L` M1–3, `₹3–5L` M4–6, `₹8–15L` M7–12 planning model).
