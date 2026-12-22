# RKS Four-Layer Company Memory Design

**Implementation:** `backend/models/enterprise.py` (`MemoryEntry`), `backend/orchestration/memory_service.py`, `backend/api/enterprise.py` (`/api/v1/enterprise/memory*`).

## 1. Memory Layers & Isolation
| Layer | Partition Scope | Retention & Security Rules |
| :--- | :--- | :--- |
| **L1 — Session (`L1_SESSION`)** | `mission_context` | Active mission working state; default 14-day TTL auto-purged by `purge_expired_memory`. |
| **L2 — Archive (`L2_ARCHIVE`)** | `execution_archive` | Completed/approved missions auto-compressed & synced to `documents` / `knowledge_chunks`. |
| **L3 — Company Knowledge (`L3_KNOWLEDGE`)** | `culture`, `decisions`, `learnings`, `tech_stack`, `service_catalog`, `customer_knowledge` | Versioned (`supersedes_id`), deduplicated by SHA-256, customer/project isolated (`customer_id`, `project_id`). |
| **L4 — Founder Preferences (`L4_PREFERENCE`)** | `founder_preference`, `approval_rule` | Highest retrieval priority; `founder_only` scope blocked (`403`) for non-Founder seats. |

## 2. Guardrails & Token Optimization
- **Secret Redaction:** `redact_sensitive_text()` scrubs `AIza*`, `sk-*`, `ghp_*`, `AKIA*`, and private keys prior to insert.
- **Prompt Injection Defense:** External/untrusted inputs flagged and wrapped via `isolate_untrusted_content`.
- **Token Budget:** `retrieve_mission_context()` injects compressed `summary_text` strictly capped at `<= 400` tokens by default (`L4` preferences prioritized).
