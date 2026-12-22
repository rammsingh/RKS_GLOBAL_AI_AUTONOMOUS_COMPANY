# Budget & Cost Model (INR 25,000–50,000 / Month)

**Target Monthly Range:** INR 25,000 – INR 50,000  
**Hard Monthly Ceiling:** INR 50,000 (enforced atomically in backend `budgeting` service)

---

## 1. Monthly Planning Allocation (Baseline ₹40,000 Scenario)

| Cost Category | Planned Range (INR) | Baseline Scenario (INR) | Notes |
| :--- | :---: | :---: | :--- |
| **AI Model APIs** (Gemini, OpenAI, DeepSeek) | 10,000 – 20,000 | 15,000 | Deterministic code & Gemini Flash handle ~85% of tasks; 100 agent caps & 10 dept caps sum to exact ₹20,000 ceiling |
| **AWS Compute** (EC2 `t3.medium` / `t3.large` + EBS) | 8,000 – 15,000 | 12,000 | Keeps existing `t3.micro` n8n isolated or upgraded cleanly |
| **Storage & Backups** (S3 + EBS snapshots) | 2,000 – 4,000 | 3,000 | Documents, Media Studio artifacts, pg_dump encrypted backups |
| **External Integrations** (WhatsApp Business, Email SES/SMTP) | 2,000 – 4,000 | 3,500 | Pay-as-you-go conversation & email volume |
| **Monitoring & Logs** (Self-hosted Prometheus/Grafana) | 1,000 – 2,000 | 1,500 | Self-hosted in Docker to avoid expensive SaaS APM bills |
| **Contingency Reserve** | 2,000 – 5,000 | 5,000 | Strictly within ₹2,000–5,000 range; absorbs campaign spikes |
| **Total** | **25,000 – 50,000** | **40,000** | **₹10,000 buffer below ₹50,000 absolute hard cap** |

---

## 2. Backend-Enforced Spending Thresholds

| Monthly Spend (INR) | Automated Backend Action |
| :---: | :--- |
| **₹25,000 (50%)** | `warning` alert emitted to `H01` & `H02`, logged in `incidents` / `notifications` |
| **₹35,000 (70%)** | `review_mode`: Non-essential scheduled & low-priority marketing/R&D runs throttled; `MGT-008` triggers cost review |
| **₹42,500 (85%)** | `founder_approval_required`: All new paid LLM dispatches require explicit `H01` budget override approval |
| **₹50,000 (100%)** | `hard_stop`: Absolute ceiling—backend refuses ALL new paid AI reservations atomically (no bypass flag); deterministic `₹0` tasks and critical admin/HITL actions continue |

---

## 3. Hierarchical Cap Integrity & Atomic Reservation Flow

1. **No Collective Cap Bypass:** All 100 individual agent caps sum strictly to each parent department cap (`MGT` ₹2,700 + `SAL` ₹3,400 + `MKT` ₹2,150 + `DEV` ₹4,250 + `DAT` ₹1,850 + `SUP` ₹1,800 + `FIN` ₹1,050 + `HR` ₹750 + `RND` ₹1,400 + `OPS` ₹650 = **₹20,000** AI API ceiling), well inside the **₹50,000** global ceiling.
2. **Pre-Flight Reservation:** Before invoking any paid LLM provider, the Model Router computes `estimated_cost_inr` from `max_token_budget` and calls `reserve_budget(...)` inside a transaction locking `budget_policies` (`SELECT ... FOR UPDATE`).
3. **Concurrent Safety:** Simultaneous workers cannot race past global (₹50,000), AI sub-cap (₹20,000), daily (₹2,500), department, or agent caps.
4. **Post-Execution Reconciliation & Anomaly Detection:** Actual tokens settle `cost_ledger` (`settled_inr`) and release unused funds; runs exceeding 3× reservation (>₹100) log a `cost_anomaly` incident.
