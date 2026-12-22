# RKS Mission Lifecycle Engine Design

**Implementation:** `backend/models/enterprise.py` (`Mission`, `MissionStep`), `backend/orchestration/mission_engine.py`, `backend/api/enterprise.py` (`/api/v1/enterprise/missions*`).

## 1. Durable State Machine
- **Happy Path:** `CREATED → DECOMPOSING → PLANNED → DELEGATED → EXECUTING → REPORTING → REVIEWING → AWAITING_APPROVAL → APPROVED → COMPLETED`
- **Exception & Control States:** `REVISION_REQUESTED`, `PARTIALLY_COMPLETED`, `SUSPENDED`, `FAILED`, `CANCELLED`, `RECOVERY_AFTER_RESTART`
- **Checkpoints & Recovery:** Every state transition persists `checkpoint_json` and parent `Task` linkage; `recover_missions_after_restart()` moves interrupted in-flight missions (`DECOMPOSING`..`REPORTING`) to `RECOVERY_AFTER_RESTART`.

## 2. Think–Act–Observe (`TAO`) Execution Cycle
Each delegated `MissionStep` runs `_run_think_act_observe(...)` recording an immutable trace in `tao_trace_json`:
1. `THINK` — Summarizes mission objective + injected L1–L4 context.
2. `SELECT_TOOL` — Resolves mapped `SkillDefinition` (`SKL-*`).
3. `CHECK_PERMISSION` — Validates agent `is_active`, `!is_paused`, `SkillDefinition.is_sandboxed`, and `budget_remaining > 0` (escalates if blocked).
4. `EXECUTE` — Invokes `route_and_execute` with atomic budget reservation.
5. `OBSERVE` — Captures provider, token cost, and output length.
6. `VALIDATE` — Verifies non-empty deliverable and `max_steps` ceiling.
7. `COMPLETE` — Records `duration_ms` and step `cost_inr`.
