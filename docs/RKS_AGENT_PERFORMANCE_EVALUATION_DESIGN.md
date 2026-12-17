# RKS Agent Performance Evaluation Design

**Implementation:** `backend/orchestration/mission_engine.py` (`compute_agent_performance`), `GET /api/v1/enterprise/performance`, rendered inside Command Center (`2. AI Workforce` / `4. Agent Registry`).

## 1. Strictly Measured Metrics (Zero Fabricated Activity)
Every agent's KPIs are aggregated directly from persisted PostgreSQL/SQLite records (`agent_runs`, `mission_steps`, `model_usage`, and `approvals`):
- `assigned_tasks` = `count(agent_runs) + count(mission_steps)`
- `completed_tasks` & `failed_tasks` (`dead_letter` included)
- `success_rate_pct` = `completed / assigned * 100`
- `avg_execution_ms` = mean runtime across measured executions
- `total_cost_inr` & `cost_per_task_inr` (`model_usage` + `mission_steps.cost_inr`)
- `rework_count` (retries / revisions)
- `human_rejection_rate_pct` = `rejected approvals / total approvals * 100`
- `provider_failures` = failed external LLM calls (`ModelUsage.success == False`)
