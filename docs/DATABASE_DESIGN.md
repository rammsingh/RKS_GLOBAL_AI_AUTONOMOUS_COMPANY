# Database Design Specification (PostgreSQL + pgvector)

**Engine:** PostgreSQL 16+ / 18 with `pgvector` extension (SQLite WAL supported in local dev/tests via `EmbeddingVector` TypeDecorator)  
**ORM / Migrations:** SQLAlchemy 2.x + Alembic (`d23b6a6344b1` → `27f54f643f6f` → `e252293d7d8a` → `d7c7365693f3` → `52c7c5743e7b` → `8f3a1c92e410`)  
**Current Implemented Tables:** **71 tables** (`41` core + `7` Phase 2 + `6` ADM + `10` Enterprise Mission/50Cr + `7` Paperclip Capability tables). See [DATABASE_SCHEMA_INVENTORY.md](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/docs/archive/DATABASE_SCHEMA_INVENTORY.md) for the historical inventory.

---

## 1. Implemented Entity Groups (41 Tables)

### A. Identity, RBAC & Organization (7 tables)
1. `users` — Actual human employee accounts (`tenant_id`, `username`, `email`, `full_name`, `password_hash`, `is_active`, `is_founder`, `org_role`, `job_title`, `department_code`, `experience_band`, `profile_summary`, `skills_json`, `allowed_modules_json`, `must_reset_password`, `password_changed_at`, `reporting_to_user_id`, `mfa_enabled`, `deleted_at`)
2. `roles` — 10 configurable supervisory seats (`H01`–`H10`) + system roles
3. `permissions` — Granular resource/action permissions
4. `user_roles` — Multi-seat assignment + time-bounded delegation (`delegated_to_user_id`, `valid_from`, `valid_until`)
5. `role_permissions` — Role-to-permission join table
6. `departments` — 10 business departments (`monthly_budget_inr` summing to ₹20,000 AI cap, `is_paused`)
7. `system_settings` — Global config, `global_kill_switch`, worker concurrency, retention policies

### B. Agent Registry, Capabilities & Memory (6 tables)
8. `agents` — 100 specialized agents (`agent_code`, `execution_type`, `permission_level`, `model_preference`, `monthly_budget_inr` summing to ₹20,000 AI cap)
9. `agent_versions` — Version-controlled system instructions, I/O schemas, evaluation criteria
10. `agent_tools` — Least-privilege tool allowlist (`requires_approval`, `risk_tier`)
11. `agent_permissions` — Agent resource/action scope rules
12. `agent_memory` — **Short-term execution memory only** (strictly isolated from `system_instructions`)
13. `agent_schedules` — Cron/interval definitions for the 25 scheduled agents

### C. Orchestration, Tasks & Workflows (7 tables)
14. `tasks` — Idempotent business tasks (`idempotency_key`, complexity/token/cost constraints)
15. `task_dependencies` — Task DAG edges
16. `task_assignments` — Agent assignment history
17. `agent_runs` — Execution attempts, LangGraph checkpoints, worker IDs, DLQ flags
18. `agent_messages` — Controlled inter-agent messaging
19. `workflow_definitions` — LangGraph & n8n (`WF01`–`WF15`) workflow metadata
20. `workflow_executions` — Workflow run state & correlation IDs

### D. Human-in-the-Loop Approvals (2 tables)
21. `approvals` — Central HITL queue (`requesting_agent_id`, `action_category`, `risk_level`, `assigned_seat_code`, `status`)
22. `approval_history` — Immutable human decision audit log

### E. Business Domain, Knowledge & Operations (11 tables)
23. `business_leads` — Sales leads (`icp_score`, `qualification_status`, `estimated_value_inr`)
24. `customers` — Customer master (`gstin`, billing info)
25. `projects` — Delivery/dev/BI projects
26. `proposals` — Client proposals linked to `approvals`
27. `campaigns` — Marketing campaigns (`media_studio_project_id`)
28. `documents` — Document registry (`trust_level`, `sha256_hash`, `retention_until`)
29. `knowledge_chunks` — Vector-searchable knowledge (`EmbeddingVector(384)` → `pgvector` `VECTOR(384)` on PostgreSQL, `JSON` on SQLite)
30. `support_tickets` — Omni-channel customer support tickets
31. `invoices` — Client invoices & GST amounts linked to `approvals`
32. `job_openings` — HR job requisitions
33. `candidates` — Candidate pipeline & screening scores

### F. Model Router, Cost Ledger, Integrations & Audit (8 tables)
34. `model_providers` — Provider registry (`deterministic`, `gemini`, `openai`, `deepseek`, `ollama`)
35. `model_usage` — Per-call token accounting, latency, and INR cost
36. `cost_ledger` — Atomic reservations (`reserved_inr`, `settled_inr`, `status`)
37. `budget_policies` — Monthly hard limit (`₹50,000`), thresholds (`₹25k`/`₹35k`/`₹42.5k`), daily cap (`₹2,500`)
38. `integrations` — Adapter configs & health status (n8n, Media Studio, WhatsApp, Email, Google Workspace, GitHub, S3, LinkedIn, Instagram, Accounting)
39. `audit_logs` — Append-only security & operational audit trail
40. `incidents` — Failures, cost anomalies, prompt-injection & security alerts
41. `notifications` — In-app notifications per supervisory seat

---

## 2. Implemented Phase 2 Schema Extensions (7 Tables → 48 Cumulative)

1. `service_catalog_items` — RKS IT Services & Consulting portfolio catalog
2. `rate_cards` — Role/vertical hourly & fixed pricing tiers
3. `quotations` — Client quotations (one-time + MRC + GST/multi-currency + HITL approval link)
4. `quotation_versions` — Version history & PDF artifact references
5. `products` — RKS AI Products Ecosystem registry & logical boundary metadata
6. `corporate_compliance_items` — OPC legal feasibility & MCA/GST/PAN/DPIIT checklist
7. `expenses` — Non-AI operational expense tracking (AWS, storage, SaaS)

---

## 3. Implemented Module 25 (ADM) Schema Extensions (6 Tables → 54 Total)

49. `adm_company_profiles` — Verified RKS Global AI company profile drafts, edits, and versions
50. `adm_gst_reminders` — GST filing calendar (`GSTR-1`, `GSTR-3B`, `GSTR-9`), due dates, escalations, and human verification refs
51. `adm_whatsapp_templates` — English & Hindi WhatsApp templates linked to mandatory HITL approvals
52. `adm_offer_letters` — Restricted employee offer letters linked to `candidates`, `job_openings`, and HITL approvals
53. `adm_offer_letter_versions` — Immutable offer letter revision history
54. `adm_task_registry` — Extensible Admin & HR task registry (tracks verified tasks and `pending_discovery` placeholders)

---

## 4. Implemented Enterprise Mission, 4-Layer Memory & ₹50 Cr Revenue Tables (10 Tables → 64 Total)

55. `memory_entries` — 4-layer company memory (`L1_SESSION`..`L4_PREFERENCE`), SHA-256 dedup, `supersedes_id` versioning, customer/project isolation
56. `missions` — Durable mission state machine (`16` states incl. `RECOVERY_AFTER_RESTART`)
57. `mission_steps` — Hierarchical CEO→Director→Specialist steps & 7-stage TAO execution trace
58. `skill_definitions` — 12-domain sandboxed & permission-controlled enterprise skills
59. `revenue_engines` — Configurable ₹50 Cr 3-engine targets (`ENG-01..03`) + isolated `FITNEX-INC`
60. `revenue_contracts` — Multi-year FY1-prorated contract bookings, recognized revenue, cash collected, HITL link
61. `delivery_milestones` — Project deliverables, change requests, QA evidence & customer acceptance
62. `client_health_records` — Account health, SLA status, CSAT & recurring MRR
63. `execution_roadmap_items` — 30-Day Execution Control Tower (`Weeks 1–4`)
64. `deal_model_assumptions` — Configurable planning assumptions (`PLANNING_MODEL_NOT_BOOKINGS`)

---

## 5. Implemented Paperclip Capabilities Extensions (7 Tables → 71 Total + `tasks` Columns)
*(Added columns on `tasks`: `checkout_run_id`, `checkout_worker_id`, `checkout_expires_at`, `wakeup_coalesce_key`, `is_private`, `allowed_seat_codes_json`)*

65. `agent_eval_suites` — Saved gold test cases & minimum pass thresholds per agent
66. `agent_eval_runs` — Immutable evaluation runs blocking unsafe `AgentVersion` promotions
67. `cli_harness_jobs` — Sandboxed CLI & isolated Git worktree runs (`git_diff_review`, `pytest_verifier`, `tsc_verifier`, `gemini_cli`, `claude_code`, `codex`) with `cli_harness_merge` HITL link
68. `agent_chat_threads` — Persistent 1-on-1 interactive chat threads with optional `is_private` & Mission/Task links
69. `agent_chat_messages` — Multi-turn conversation history (`user`, `agent`, `system`)
70. `document_review_comments` — Anchored inline review comments (`proposal`, `quotation`, `company_profile`)
71. `tool_gateway_rules` — Runtime tool gateway rules (`allowed` | `ask_first` | `off`) enforced in `mission_engine.py`

---

## 6. Indexing, Retention & Isolation Rules

- **Tenant & Product Isolation:** Business, task, knowledge, and ledger tables enforce `tenant_id` filtering in repositories; product/customer boundaries prevent cross-product leakage.
- **Budget Atomicity:** `cost_ledger` reservations lock `budget_policies` (`SELECT ... FOR UPDATE`) before any paid LLM call.
- **Retention Policies:** `agent_memory` auto-purged after 14 days; `audit_logs`, `cost_ledger`, `approval_history` retained minimum 7 years; business entities use `deleted_at` soft deletion.
