# Security, Governance & Human-in-the-Loop Policy

## 1. Security Architecture

1. **Authentication & Session Security:**
   - Passwords hashed with Argon2id (`argon2-cffi` / `passlib`).
   - Short-lived JWT access tokens + HttpOnly/SameSite=Lax refresh/session cookies + CSRF double-submit token protection for browser mutations.
   - Rate limiting on auth, orchestration, and webhook endpoints.
2. **Role-Based Access Control (RBAC), 10 Human Employees & 10 Supervisory Seats:**
   - Target organization: **10 actual human employees** mapped onto **10 configurable supervisory seats (`H01`–`H10`)**. One employee can hold multiple seats; active employee headcount is reported separately from filled seat count.
   - Approvals support time-bounded delegation (`valid_from <= now <= valid_until`) and temporary reassignment.
   - Only `H01` (Founder / CEO) can override `₹42,500` budget locks, toggle the global kill switch, or authorize critical contracts, statutory/OPC actions, and production deployments. (Note: `₹50,000` absolute hard ceiling cannot be overridden by any runtime flag.)
3. **Least-Privilege Agent Permissions:**
   - Five permission tiers (`L1_READ_ONLY` through `L5_ORCHESTRATOR`).
   - Every agent run validates tool invocations against its database-backed `agent_tools` allowlist and `agent_permissions`.
   - Agents **cannot** spawn unapproved agents, modify their own privileges, or approve their own restricted actions.
4. **Prompt Injection & Untrusted Data Isolation:**
   - External emails, web pages, scraped leads, WhatsApp messages, and uploaded documents are tagged `trust_level = untrusted_external`.
   - Untrusted inputs are wrapped in explicit structural delimiters and stripped of instruction-override patterns before LLM routing.
   - Short-term `agent_memory` is strictly separated from `agent_versions.system_instructions` and never injected as system policy.
5. **Secrets Management:**
   - Zero secrets in Git, frontend bundles, logs, or agent prompts.
   - Production loads secrets from AWS Secrets Manager or encrypted environment variables; logs redact keys/tokens automatically.
6. **Sandboxed Execution:**
   - Engineering agents execute code/tests inside isolated workspace sandboxes with restricted filesystem paths and timeouts—never arbitrary host shell access in production.

---

## 2. Human-in-the-Loop (HITL) Mandatory Approval Matrix

Backend execution gates **block** any restricted tool call until an `approvals` record has `status = 'approved'` verified at execution time by a different authorized human (`approver_user_id` ≠ agent):

| Action Category | Risk Level | Required Approver Seat(s) |
| :--- | :---: | :--- |
| External sales outreach emails (initial phase) | `medium` | `H03` or `H01` |
| WhatsApp outbound campaigns | `high` | `H03` / `H09` or `H01` |
| Social media publishing (LinkedIn, Instagram) | `medium` | `H04` or `H01` |
| Client proposals, quotations & discount/pricing commitments | `high` | `H03` (escalating to `H01`) |
| Contracts & vendor POs | `critical` | `H01` |
| Invoices (final issue), payments & refunds | `critical` | `H08` + `H01` (critical: `H01` final authority) |
| Tax / GST data, statutory filings & OPC legal changes | `critical` | `H08` + `H01` (separate legal workflow) |
| Production deployments & DB destructive ops | `critical` | `H05` / `H06` + `H01` (critical: `H01` final authority) |
| Customer data exports | `high` | `H05` / `H09` or `H01` |
| Budget extension above ₹42,500 (never > ₹50,000 ceiling) | `critical` | `H01` |

---

## 3. Emergency Controls & Auditability

- **Global Emergency Stop (`global_kill_switch`):** Immediately halts new task dispatching, pauses active queues, and cancels queued non-critical runs.
- **Department Kill Switch (`departments.is_paused`):** Isolates and stops a single department without disrupting others.
- **Circuit Breaker:** Automatically pauses an agent and raises an `incidents` record on repeated consecutive failures or cost anomalies.
- **Immutable Audit Trail:** Every login, approval decision, permission change, budget override, kill switch toggle, and agent action writes to `audit_logs`.
