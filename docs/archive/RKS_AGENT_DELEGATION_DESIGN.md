# RKS Hierarchical Agent Delegation Design

**Implementation:** `backend/orchestration/mission_engine.py` (`launch_mission`, `_route_workstream`), preserving all **100** registered agents and **10** canonical departments.

## 1. Delegation Topology
1. **Tier 1 — AI CEO (`MGT-001`):** Receives objective, enforces Global Kill Switch and Budget Policy, retrieves 4-layer memory context, creates parent `Mission` & `Task`, and logs `AuditLog`.
2. **Tier 2 — Department Leader (`SAL-001`, `MKT-001`, `DEV-001`, `DAT-001`, `SUP-001`, `FIN-001`, `HR-001`, `RND-001`, `OPS-001`, `MGT-002`):** Validates department pause status, plans specialist steps (`depends_on_step_indices_json: [1]`), and exchanges traceable `AgentMessage` handoffs.
3. **Tier 3 — Specialists:** Execute scoped tasks (`depends_on: [2]`) using `AgentTool` allowlists and `SkillDefinition` controls.

## 2. Anti-Runaway Safeguards
- `assert_no_runaway_loop()` caps depth (`MAX_DELEGATION_DEPTH = 5`) and blocks spawning outside the seeded 100-agent registry.
- Agents cannot modify permissions, approve their own `Approval` requests, or bypass department caps.
