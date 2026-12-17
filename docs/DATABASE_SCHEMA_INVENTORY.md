# Authoritative Database Schema Inventory (v1.0 + ADM + Enterprise 50Cr)

**Alembic Head Revision:** `d7c7365693f3_add_enterprise_mission_memory_50cr_.py`  
**Verified SQLAlchemy Table Count:** **64 Implemented Tables** (`41` core + `7` Phase 2 commercial/OPC + `6` Module 25 ADM + `10` Enterprise Mission/Memory/50Cr tables)  
**Vector Column Standard:** `knowledge_chunks.embedding` uses `EmbeddingVector(384)` (`pgvector` `VECTOR(384)` on PostgreSQL; `JSON` on SQLite).

---

## 1. Why Original 35 vs. 41 Tables Differed
- `DATABASE_DESIGN.md` originally numbered 35 conceptual table slots while mentioning `user_roles` and `role_permissions` inline (`+2 = 37`, plus `workflow_executions` was numbered `#18` making `37` entries across `#1..#35`!).
- During implementation (`backend/models/operations.py`), **4** operational business tables (`support_tickets`, `invoices`, `job_openings`, `candidates`) were added to avoid mock data in Support, Finance, and HR dashboards, bringing the real Alembic schema to **41 tables**.

---

## 2. Complete Inventory of All 41 Implemented Tables

| # | Table Name | Domain | Columns | FKs | Indexes | Tenant Col | Soft Delete |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| 1 | `users` | Identity & RBAC | 12 | 0 | 3 | Yes | Yes |
| 2 | `roles` | Identity & RBAC (`H01`–`H10`) | 9 | 0 | 3 | Yes | No |
| 3 | `permissions` | Identity & RBAC | 7 | 0 | 1 | No | No |
| 4 | `user_roles` | Identity & Delegation | 10 | 3 | 1 | Yes | No |
| 5 | `role_permissions` | Identity & RBAC | 3 | 2 | 0 | No | No |
| 6 | `departments` | Organization (10 Depts) | 11 | 0 | 2 | Yes | No |
| 7 | `system_settings` | Kill Switch & Config | 7 | 0 | 2 | Yes | No |
| 8 | `agents` | 100-Agent Registry | 19 | 1 | 5 | Yes | No |
| 9 | `agent_versions` | Versioned Instructions & Schemas | 12 | 1 | 2 | No | No |
| 10 | `agent_tools` | Least-Privilege Tool Allowlist | 10 | 1 | 1 | No | No |
| 11 | `agent_permissions` | Agent Resource Scope Rules | 8 | 1 | 1 | No | No |
| 12 | `agent_memory` | Short-Term Execution Memory | 10 | 1 | 4 | Yes | No |
| 13 | `agent_schedules` | 25 Scheduled Agent Crons | 11 | 1 | 2 | Yes | No |
| 14 | `tasks` | Business Tasks & Constraints | 25 | 3 | 7 | Yes | Yes |
| 15 | `task_dependencies` | Task DAG Edges | 4 | 2 | 2 | No | No |
| 16 | `task_assignments` | Agent Task Assignments | 8 | 2 | 3 | Yes | No |
| 17 | `agent_runs` | Execution Attempts & Checkpoints | 19 | 3 | 5 | Yes | No |
| 18 | `agent_messages` | Inter-Agent Messaging | 9 | 3 | 5 | Yes | No |
| 19 | `workflow_definitions` | LangGraph & n8n Definitions | 12 | 0 | 2 | Yes | No |
| 20 | `workflow_executions` | Workflow Run State | 12 | 1 | 4 | Yes | No |
| 21 | `approvals` | HITL Approval Queue | 21 | 5 | 6 | Yes | No |
| 22 | `approval_history` | Immutable Approval Decisions | 7 | 3 | 1 | No | No |
| 23 | `business_leads` | Sales CRM Leads | 18 | 0 | 4 | Yes | Yes |
| 24 | `customers` | Customer Master | 11 | 0 | 3 | Yes | Yes |
| 25 | `projects` | Delivery/Dev/BI Projects | 12 | 1 | 5 | Yes | Yes |
| 26 | `proposals` | Client Proposals | 14 | 3 | 4 | Yes | Yes |
| 27 | `campaigns` | Marketing Campaigns | 12 | 0 | 2 | Yes | Yes |
| 28 | `documents` | Document Registry (`trust_level`) | 12 | 0 | 2 | Yes | Yes |
| 29 | `knowledge_chunks` | Semantic RAG (`EmbeddingVector(384)`) | 8 | 1 | 2 | Yes | No |
| 30 | `support_tickets` | Customer Support Tickets | 17 | 1 | 4 | Yes | Yes |
| 31 | `invoices` | Finance Invoices & GST | 15 | 2 | 5 | Yes | Yes |
| 32 | `job_openings` | HR Job Requisitions | 9 | 0 | 2 | Yes | Yes |
| 33 | `candidates` | HR Candidate Screening | 11 | 1 | 3 | Yes | Yes |
| 34 | `model_providers` | AI Provider Configs | 10 | 0 | 1 | No | No |
| 35 | `model_usage` | Token & Cost Accounting | 14 | 3 | 6 | Yes | No |
| 36 | `cost_ledger` | Atomic Budget Reservations | 13 | 2 | 5 | Yes | No |
| 37 | `budget_policies` | Monthly Thresholds & Hard Caps | 12 | 0 | 2 | Yes | No |
| 38 | `integrations` | External Adapter Health | 13 | 0 | 2 | Yes | No |
| 39 | `audit_logs` | Append-Only Security Audit | 10 | 0 | 4 | Yes | No |
| 40 | `incidents` | Cost & Security Anomalies | 11 | 0 | 4 | Yes | No |
| 41 | `notifications` | Seat Notifications | 9 | 1 | 2 | Yes | No |

---

## 3. Implemented Phase 2 Commercial, Product & OPC Tables (7 Tables → 48 Cumulative)

| # | Table Name | Purpose |
| :---: | :--- | :--- |
| 42 | `service_catalog_items` | IT Services & Consulting service catalogue |
| 43 | `rate_cards` | Role/vertical hourly & fixed pricing rate cards |
| 44 | `quotations` | Client quotations (one-time, MRC, GST, discount approval link) |
| 45 | `quotation_versions` | Version history & PDF export artifact tracking |
| 46 | `products` | RKS AI Products Ecosystem registry & logical product boundaries |
| 47 | `corporate_compliance_items` | OPC legal feasibility & MCA/GST/PAN/DPIIT checklist |
| 48 | `expenses` | Non-AI operational expense tracking (AWS, storage, SaaS) |

---

## 4. Implemented Module 25 (ADM) Tables (6 Additive Tables → 54 Total)

| # | Table Name | Purpose | Columns | FKs | Tenant Col | Soft Delete |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: |
| 49 | `adm_company_profiles` | Verified RKS Global AI company introduction drafts & versions | 12 | 1 (`users`) | Yes | Yes |
| 50 | `adm_gst_reminders` | GST filing calendar (`GSTR-1`/`GSTR-3B`/`GSTR-9`), escalations, verification refs | 13 | 1 (`users`) | Yes | No |
| 51 | `adm_whatsapp_templates` | Bilingual EN/HI WhatsApp templates gated by HITL approvals | 13 | 1 (`approvals`) | Yes | Yes |
| 52 | `adm_offer_letters` | Restricted HR/Founder offer letters with CTC & HITL gate | 18 | 3 (`candidates`, `job_openings`, `approvals`) | Yes | Yes |
| 53 | `adm_offer_letter_versions` | Offer letter version snapshots | 6 | 1 (`adm_offer_letters`) | No | No |
| 54 | `adm_task_registry` | Extensible Admin/HR task registry (`active` + `pending_discovery`) | 11 | 0 | Yes | No |

---

## 5. Implemented Enterprise Mission, 4-Layer Memory & 50-Crore Revenue Tables (10 Tables → 64 Total)

| # | Table Name | Purpose | Tenant Col | Soft Delete |
| :---: | :--- | :--- | :---: | :---: |
| 55 | `memory_entries` | 4-Layer company memory (`L1–L4`), versioning, dedup & isolation | Yes | Yes |
| 56 | `missions` | Durable 16-state mission execution engine + checkpoints | Yes | Yes |
| 57 | `mission_steps` | Hierarchical delegation & 7-stage `TAO` trace | Yes | No |
| 58 | `skill_definitions` | 12-domain sandboxed enterprise skills registry | Yes | No |
| 59 | `revenue_engines` | 3-engine ₹50 Cr targets + incubated FitNex isolation | Yes | No |
| 60 | `revenue_contracts` | Signed contracts with FY1 proration, collections & H01 HITL link | Yes | Yes |
| 61 | `delivery_milestones` | Delivery milestones, QA gate & client acceptance | Yes | No |
| 62 | `client_health_records` | Customer SLA health, CSAT & recurring MRR | Yes | No |
| 63 | `execution_roadmap_items` | 30-Day Execution Control Tower (`Week 1–4`) | Yes | No |
| 64 | `deal_model_assumptions` | Configurable deal planning assumptions | Yes | No |
