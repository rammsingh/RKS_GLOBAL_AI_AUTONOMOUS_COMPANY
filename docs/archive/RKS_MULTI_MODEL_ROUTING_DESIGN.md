# RKS Multi-Model Routing Design

**Implementation:** `backend/routing/model_router.py` (`select_candidate_chain`, `route_and_execute`).

## 1. Routing Policy
| Workload Profile | Ordered Provider Chain | Notes |
| :--- | :--- | :--- |
| `deterministic` / `complexity=low` | `deterministic (rule-engine-v1)` | **₹0 cost** for classification, scoring, arithmetic, SLA checks |
| `private` / `confidential` | `ollama` -> `deterministic` | Keeps sensitive client/internal payloads off public APIs |
| `reasoning` / `high` | `gemini Pro` -> `openai` -> `deepseek-reasoner` -> `deterministic` | Complex architecture, proposals, contracts |
| `coding` | `openai` -> `deepseek-chat` -> `gemini Flash` -> `deterministic` | Engineering tasks in production |
| `standard` | `gemini Flash` -> `deepseek-chat` -> `openai` -> `deterministic` | Economical routine drafting |

## 2. Atomic Financial & Key Safety
- Never calls any external provider unless valid credentials are configured in `.env`.
- Every non-zero call executes `reserve_budget()` (`SELECT ... FOR UPDATE` + per-tenant asyncio lock) beforehand and `reconcile_budget()` + `ModelUsage` logging afterward.
- Consumer AI subscriptions are never assumed to confer paid API credits.
