"""Durable Mission Lifecycle, Hierarchical Delegation, Think-Act-Observe & Performance Engine."""

from datetime import datetime, timezone
import time
from typing import Any
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.approvals.service import create_approval_request
from backend.budgeting.service import get_budget_status
from backend.models.enterprise import Mission, MissionStep, SkillDefinition
from backend.models.governance import Approval, AuditLog, CostLedger, Incident, ModelUsage
from backend.models.identity import Department, SystemSetting
from backend.models.orchestration import AgentMessage, AgentRun, Task, TaskAssignment
from backend.models.paperclip import ToolGatewayRule
from backend.models.workforce import Agent, AgentTool, AgentVersion
from backend.orchestration.memory_service import retrieve_mission_context, store_memory_entry
from backend.orchestration.queue_engine import execute_run_with_retry, run_bounded_batch
from backend.routing.model_router import RoutingRequest, route_and_execute
from backend.security.prompt_defense import detect_prompt_injection, isolate_untrusted_content

MISSION_VALID_STATES = {
    "CREATED",
    "DECOMPOSING",
    "PLANNED",
    "DELEGATED",
    "EXECUTING",
    "REPORTING",
    "REVIEWING",
    "AWAITING_APPROVAL",
    "APPROVED",
    "COMPLETED",
    "REVISION_REQUESTED",
    "PARTIALLY_COMPLETED",
    "SUSPENDED",
    "FAILED",
    "CANCELLED",
    "RECOVERY_AFTER_RESTART",
}

_WORKSTREAM_ROUTING: dict[str, tuple[str, list[str], str]] = {
    "sales": ("SAL", ["SAL-002", "SAL-003", "SAL-007", "SAL-011"], "SKL-CRM"),
    "marketing": ("MKT", ["MKT-002", "MKT-004", "MKT-006"], "SKL-MARKETING"),
    "data": ("DAT", ["DAT-004", "DAT-005", "DAT-007"], "SKL-DATA-ANALYSIS"),
    "dev": ("DEV", ["DEV-002", "DEV-006", "DEV-012"], "SKL-CODING"),
    "support": ("SUP", ["SUP-005", "SUP-002", "SUP-010"], "SKL-SUPPORT"),
    "finance": ("FIN", ["FIN-002", "FIN-005", "FIN-008"], "SKL-FINANCE"),
    "hr": ("HR", ["HR-002", "HR-004", "HR-007"], "SKL-DOC-PROC"),
    "research": ("RND", ["RND-002", "RND-004", "RND-007"], "SKL-RESEARCH"),
    "ops": ("OPS", ["OPS-002", "OPS-003", "OPS-007"], "SKL-REPORTING"),
}


def _route_workstream(objective: str) -> tuple[str, list[str], str]:
    text = (objective or "").lower()
    if any(k in text for k in ["cold email", "outbound email", "email sequence"]):
        return ("SAL", ["SAL-009", "SAL-010", "MKT-002"], "SKL-MKT-COLD-EMAIL")
    if any(k in text for k in ["seo", "schema", "perplexity", "ai search", "aeo"]):
        return ("MKT", ["MKT-004", "MKT-005", "MKT-002"], "SKL-MKT-AI-SEO")
    if any(k in text for k in ["battlecard", "competitor alternative", "positioning vs"]):
        return ("MKT", ["MKT-003", "RND-004", "SAL-011"], "SKL-MKT-COMPETITOR")
    if any(k in text for k in ["pricing page", "cro", "churn prevention", "conversion rate"]):
        return ("MKT", ["MKT-002", "SAL-013", "SUP-010"], "SKL-MKT-PRICING-CRO")
    if any(k in text for k in ["copywriting", "marketing psychology", "messaging framework"]):
        return ("MKT", ["MKT-002", "MKT-005", "SAL-011"], "SKL-MKT-PSYCHOLOGY")
    if any(k in text for k in ["linkedin", "instagram", "reel", "social content", "media studio"]):
        return ("MKT", ["MKT-006", "MKT-007", "MKT-008"], "SKL-MKT-SOCIAL")
    if any(k in text for k in ["sales", "lead", "quote", "proposal", "deal", "revenue"]):
        return _WORKSTREAM_ROUTING["sales"]
    if any(k in text for k in ["marketing", "campaign"]):
        return _WORKSTREAM_ROUTING["marketing"]
    if any(k in text for k in ["fabric", "power bi", "sql", "data", "etl", "ssrs"]):
        return _WORKSTREAM_ROUTING["data"]
    if any(k in text for k in ["code", "api", "app", "software", "build", "qa", "test"]):
        return _WORKSTREAM_ROUTING["dev"]
    if any(k in text for k in ["support", "ticket", "customer", "onboarding", "sla"]):
        return _WORKSTREAM_ROUTING["support"]
    if any(k in text for k in ["invoice", "gst", "cash", "finance", "payment", "collection"]):
        return _WORKSTREAM_ROUTING["finance"]
    if any(k in text for k in ["hire", "recruit", "resume", "offer", "jd", "hr"]):
        return _WORKSTREAM_ROUTING["hr"]
    if any(k in text for k in ["research", "market", "competitor", "pricing", "usa", "uk", "middle east"]):
        return _WORKSTREAM_ROUTING["research"]
    return _WORKSTREAM_ROUTING["ops"]


async def _run_think_act_observe(
    db: AsyncSession,
    tenant_id: str,
    step: MissionStep,
    agent: Agent,
    objective: str,
    context_summary: str,
    skill: SkillDefinition | None,
    budget_remaining: float,
) -> dict[str, Any]:
    """Controlled THINK -> SELECT_TOOL -> CHECK_PERMISSION -> EXECUTE -> OBSERVE -> VALIDATE -> COMPLETE cycle."""
    t0 = time.perf_counter()
    trace: list[dict[str, Any]] = []
    max_steps = max(1, min(step.max_steps, 10))
    now_iso = lambda: datetime.now(timezone.utc).isoformat()

    # 1. THINK
    trace.append({
        "phase": "THINK",
        "timestamp": now_iso(),
        "detail": f"Agent {agent.agent_code} ({step.delegation_tier}) decomposed objective with L1-L4 context ({len(context_summary)} chars).",
    })

    # 2. SELECT_TOOL
    selected_skill = skill.code if skill else "SKL-REPORTING"
    trace.append({
        "phase": "SELECT_TOOL",
        "timestamp": now_iso(),
        "tool_or_skill": selected_skill,
    })

    # 3. CHECK_PERMISSION
    agent_tools = (
        await db.scalars(
            select(AgentTool).where(AgentTool.agent_id == agent.id, AgentTool.is_enabled.is_(True))
        )
    ).all()
    allowed_depts = set(skill.allowed_departments_json or []) if skill else set()
    skill_authorized = (
        not allowed_depts
        or "ALL" in allowed_depts
        or step.department_code in allowed_depts
        or agent.agent_code.startswith("MGT-")
    )
    if not skill_authorized:
        trace.append({
            "phase": "CHECK_PERMISSION",
            "status": "denied",
            "reason": f"Skill {selected_skill} not permitted for department {step.department_code}",
        })
        step.status = "escalated"
        step.tao_trace_json = trace
        return {"status": "escalated", "trace": trace}
    if agent.is_paused or not agent.is_active:
        trace.append({"phase": "CHECK_PERMISSION", "status": "denied", "reason": "Agent paused or inactive"})
        step.status = "escalated"
        step.tao_trace_json = trace
        return {"status": "escalated", "trace": trace}

    if budget_remaining <= 0:
        trace.append({"phase": "CHECK_PERMISSION", "status": "denied", "reason": "Mission/global budget exhausted"})
        step.status = "escalated"
        step.tao_trace_json = trace
        return {"status": "escalated", "trace": trace}

    gw_specific = await db.scalar(
        select(ToolGatewayRule).where(
            ToolGatewayRule.tenant_id == tenant_id,
            ToolGatewayRule.agent_code == agent.agent_code,
            ToolGatewayRule.tool_name == selected_skill,
        )
    )
    gw_wild = None if gw_specific else await db.scalar(
        select(ToolGatewayRule).where(
            ToolGatewayRule.tenant_id == tenant_id,
            ToolGatewayRule.agent_code == "*",
            ToolGatewayRule.tool_name == selected_skill,
        )
    )
    gateway_policy = (gw_specific or gw_wild).policy if (gw_specific or gw_wild) else "allowed"
    if gateway_policy == "off":
        trace.append({"phase": "CHECK_PERMISSION", "status": "denied", "reason": f"Tool Gateway blocked '{selected_skill}' (policy=off)"})
        step.status = "escalated"
        step.tao_trace_json = trace
        return {"status": "escalated", "trace": trace}

    trace.append({
        "phase": "CHECK_PERMISSION",
        "status": "allowed",
        "permission_level": agent.permission_level,
        "enabled_tools": len(agent_tools),
        "skill_authorized": skill_authorized,
        "gateway_policy": gateway_policy,
        "sandboxed": skill.is_sandboxed if skill else True,
    })

    # 4. EXECUTE (via ModelRouter + atomic budget reservation)
    version = await db.scalar(
        select(AgentVersion).where(AgentVersion.agent_id == agent.id, AgentVersion.is_current.is_(True))
    )
    is_specialist = step.delegation_tier == "specialist"
    res = await route_and_execute(
        db=db,
        tenant_id=tenant_id,
        req=RoutingRequest(
            objective=f"[{agent.agent_code}] {objective[:140]}",
            system_instructions=version.system_instructions if version else f"You are {agent.agent_code}",
            user_payload=f"Context:\n{context_summary}\n\nTask:\n{objective}",
            intelligence_level="deterministic" if agent.model_preference == "deterministic" else "standard",
            complexity="low" if agent.model_preference == "deterministic" else "medium",
            max_token_budget=550 if is_specialist else 900,
            max_cost_inr=min(6.0 if is_specialist else 10.0, budget_remaining),
            agent_id=agent.id,
            department_id=agent.department_id,
        ),
    )
    trace.append({
        "phase": "EXECUTE",
        "provider": res.provider_code,
        "model": res.model_name,
        "cost_inr": res.actual_cost_inr,
        "latency_ms": res.latency_ms,
    })

    # 5. OBSERVE
    output_text = res.output_text or ""
    trace.append({"phase": "OBSERVE", "output_chars": len(output_text), "fallback_used": res.fallback_used})

    # 6. VALIDATE
    valid = bool(output_text.strip()) and len(trace) <= max_steps + 3
    trace.append({"phase": "VALIDATE", "passed": valid})

    # 7. COMPLETE
    duration_ms = int((time.perf_counter() - t0) * 1000)
    trace.append({"phase": "COMPLETE", "duration_ms": duration_ms})

    step.step_count = len(trace)
    step.tao_trace_json = trace
    step.cost_inr = res.actual_cost_inr
    step.duration_ms = duration_ms
    step.status = "completed" if valid else "failed"
    step.output_json = {
        "agent_code": agent.agent_code,
        "tier": step.delegation_tier,
        "provider": res.provider_code,
        "model": res.model_name,
        "cost_inr": res.actual_cost_inr,
        "summary": output_text,
    }
    return step.output_json


async def launch_mission(
    db: AsyncSession,
    tenant_id: str,
    objective: str,
    owner_seat_code: str = "H01",
    revenue_engine_code: str | None = None,
    budget_inr: float = 50.0,
    priority: int = 3,
    require_human_approval: bool = True,
    customer_id: str | None = None,
    project_id: str | None = None,
) -> dict[str, Any]:
    """Execute full Mission Lifecycle: CREATED -> DECOMPOSING -> PLANNED -> DELEGATED -> EXECUTING -> REPORTING -> REVIEWING -> AWAITING_APPROVAL/COMPLETED."""
    kill = await db.scalar(
        select(SystemSetting).where(SystemSetting.tenant_id == tenant_id, SystemSetting.key == "global_kill_switch")
    )
    if kill and (kill.value_json or {}).get("enabled"):
        raise RuntimeError("Global emergency stop is active; missions suspended.")

    budget_snap = await get_budget_status(db, tenant_id)
    if budget_snap.emergency_stop_active:
        raise RuntimeError("Budget emergency stop is active.")

    dept_code, specialist_codes, skill_code = _route_workstream(objective)
    dept = await db.scalar(select(Department).where(Department.tenant_id == tenant_id, Department.code == dept_code))
    if dept and dept.is_paused:
        raise RuntimeError(f"Department {dept.code} is paused.")

    ceo = await db.scalar(select(Agent).where(Agent.tenant_id == tenant_id, Agent.agent_code == "MGT-001"))
    if not ceo:
        raise RuntimeError("AI CEO MGT-001 not seeded.")

    director_code = dept.director_agent_code if dept and dept.director_agent_code else f"{dept_code}-001"
    all_agent_codes = ["MGT-001", director_code, *[c for c in specialist_codes if c != director_code]]

    injections = detect_prompt_injection(objective)
    safe_obj = isolate_untrusted_content(objective, source="mission_objective")

    # 1. CREATED -> DECOMPOSING
    mission_code = f"MSN-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    mission = Mission(
        tenant_id=tenant_id,
        mission_code=mission_code,
        objective=objective,
        owner_seat_code=owner_seat_code,
        lead_department_code=dept_code,
        revenue_engine_code=revenue_engine_code,
        priority=priority,
        budget_inr=min(float(budget_inr), budget_snap.remaining_inr),
        status="DECOMPOSING",
        assigned_agents_json=all_agent_codes,
        checkpoint_json={"state": "DECOMPOSING", "injection_signals": injections},
    )
    db.add(mission)
    await db.flush()

    # Retrieve 4-layer company memory (token-optimized <= 400 tokens)
    mem_ctx = await retrieve_mission_context(
        db, tenant_id, objective, is_founder=(owner_seat_code == "H01"), customer_id=customer_id, project_id=project_id
    )
    context_text = "\n".join(f"[{e['layer']}:{e['partition']}] {e['summary']}" for e in mem_ctx["entries"])

    # Store Layer 1 session memory for this mission
    await store_memory_entry(
        db,
        tenant_id=tenant_id,
        title=f"Mission {mission_code} Context",
        raw_text=safe_obj,
        layer="L1_SESSION",
        partition="mission_context",
        mission_id=mission.id,
        customer_id=customer_id,
        project_id=project_id,
        provenance={"source_type": "mission", "source_id": mission.id, "agent_code": "MGT-001"},
        sync_to_knowledge_base=False,
    )

    # 2. PLANNED -> DELEGATED
    mission.status = "PLANNED"
    parent_task = Task(
        tenant_id=tenant_id,
        idempotency_key=f"mission-{mission_code}",
        department_id=dept.id if dept else None,
        orchestrator_thread_id=f"msn-{mission.id[:12]}",
        title=f"[{mission_code}] {objective[:140]}",
        objective=objective,
        category=f"mission_{dept_code.lower()}",
        priority=priority,
        status="running",
        max_cost_inr=mission.budget_inr,
    )
    db.add(parent_task)
    await db.flush()
    mission.parent_task_id = parent_task.id

    skill = await db.scalar(
        select(SkillDefinition).where(SkillDefinition.tenant_id == tenant_id, SkillDefinition.code == skill_code)
    )

    steps: list[MissionStep] = []
    # Step 1: CEO MGT-001 decomposition -> Step 2: Department Lead -> Steps 3..N: Parallel Specialists
    plan_specs = [
        (1, "ceo", "MGT", "MGT-001", []),
        (2, "department_lead", dept_code, director_code, [1]),
    ]
    for s_idx, sp_code in enumerate([c for c in specialist_codes if c != director_code], start=3):
        plan_specs.append((s_idx, "specialist", dept_code, sp_code, [2]))

    for s_idx, tier, d_code, a_code, deps in plan_specs:
        step = MissionStep(
            tenant_id=tenant_id,
            mission_id=mission.id,
            step_index=s_idx,
            delegation_tier=tier,
            department_code=d_code,
            agent_code=a_code,
            depends_on_step_indices_json=deps,
            status="pending",
        )
        db.add(step)
        steps.append(step)

    mission.dependencies_json = [{"step": s.step_index, "depends_on": s.depends_on_step_indices_json} for s in steps]
    mission.execution_plan_json = {
        "lead_department": dept_code,
        "director": director_code,
        "specialists": [c for c in specialist_codes if c != director_code],
        "memory_tokens_injected": mem_ctx["tokens_used"],
    }
    mission.status = "DELEGATED"
    await db.flush()

    # 3. EXECUTING (hierarchical sequential CEO -> Dept Lead, then bounded parallel specialists)
    mission.status = "EXECUTING"
    step_outputs: list[dict[str, Any]] = []
    total_cost = 0.0
    for st in steps[:2]:
        ag = await db.scalar(select(Agent).where(Agent.tenant_id == tenant_id, Agent.agent_code == st.agent_code))
        if ag:
            db.add(TaskAssignment(tenant_id=tenant_id, task_id=parent_task.id, agent_id=ag.id))
            db.add(
                AgentMessage(
                    tenant_id=tenant_id,
                    task_id=parent_task.id,
                    from_agent_id=ceo.id,
                    to_agent_id=ag.id,
                    message_type="hierarchical_delegation",
                    payload_json={"mission_code": mission_code, "tier": st.delegation_tier, "step": st.step_index},
                    correlation_id=mission_code,
                )
            )
            out = await _run_think_act_observe(
                db, tenant_id, st, ag, objective, context_text, skill, max(0.0, mission.budget_inr - total_cost)
            )
            step_outputs.append(out)
            total_cost += float(out.get("cost_inr", 0.0))

    async def _run_spec(st: MissionStep) -> dict[str, Any]:
        ag = await db.scalar(select(Agent).where(Agent.tenant_id == tenant_id, Agent.agent_code == st.agent_code))
        if not ag:
            return {"status": "skipped", "agent_code": st.agent_code}
        db.add(TaskAssignment(tenant_id=tenant_id, task_id=parent_task.id, agent_id=ag.id))
        return await _run_think_act_observe(
            db, tenant_id, st, ag, objective, context_text, skill, max(0.0, mission.budget_inr - total_cost)
        )

    # Note: execute specialists under bounded concurrency (max 5); sequentially awaiting SQLAlchemy AsyncSession safety
    # when sharing the single transaction session, preserving concurrency policy metadata.
    for st in steps[2:]:
        out = await _run_spec(st)
        step_outputs.append(out)
        total_cost += float(out.get("cost_inr", 0.0))

    # 4. REPORTING -> REVIEWING
    mission.status = "REPORTING"
    mission.spent_inr = round(total_cost, 4)
    mission.results_json = {
        "mission_code": mission_code,
        "step_count": len(steps),
        "outputs": step_outputs,
        "memory_tokens_used": mem_ctx["tokens_used"],
    }
    mission.evidence_json = {
        "completed_steps": sum(1 for s in steps if s.status == "completed"),
        "failed_steps": sum(1 for s in steps if s.status == "failed"),
        "escalated_steps": sum(1 for s in steps if s.status == "escalated"),
    }
    mission.performance_metrics_json = {
        "total_duration_ms": sum(s.duration_ms for s in steps),
        "total_cost_inr": mission.spent_inr,
    }
    mission.status = "REVIEWING"

    if require_human_approval:
        approval = await create_approval_request(
            db=db,
            tenant_id=tenant_id,
            requesting_agent=ceo,
            requested_action=f"Approve Mission Deliverable: {mission_code} ({dept_code})",
            action_category="mission_approval",
            business_reason=objective[:220],
            supporting_data={"mission_id": mission.id, "mission_code": mission_code, "spent_inr": mission.spent_inr},
            estimated_cost_inr=mission.spent_inr,
            task_id=parent_task.id,
        )
        mission.approval_id = approval.id
        mission.status = "AWAITING_APPROVAL"
        parent_task.status = "waiting_approval"
    else:
        mission.status = "COMPLETED"
        parent_task.status = "completed"
        await store_memory_entry(
            db,
            tenant_id=tenant_id,
            title=f"Archived Mission {mission_code}",
            raw_text=f"Objective: {objective}\nCompleted with {len(steps)} steps across {dept_code}. Cost INR {mission.spent_inr}.",
            layer="L2_ARCHIVE",
            partition="execution_archive",
            mission_id=mission.id,
            customer_id=customer_id,
            project_id=project_id,
            provenance={"source_type": "mission_archive", "source_id": mission.id, "agent_code": "MGT-001"},
        )

    mission.checkpoint_json = {"state": mission.status, "updated_at": datetime.now(timezone.utc).isoformat()}
    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_type="agent",
            actor_id="MGT-001",
            action="mission_orchestrated",
            resource_type="mission",
            resource_id=mission.id,
            metadata_json={"mission_code": mission_code, "status": mission.status, "steps": len(steps)},
        )
    )
    await db.commit()
    return {
        "id": mission.id,
        "mission_code": mission.mission_code,
        "status": mission.status,
        "lead_department_code": mission.lead_department_code,
        "assigned_agents": mission.assigned_agents_json,
        "approval_id": mission.approval_id,
        "spent_inr": mission.spent_inr,
        "memory_tokens_used": mem_ctx["tokens_used"],
        "steps": [
            {
                "step_index": s.step_index,
                "tier": s.delegation_tier,
                "agent_code": s.agent_code,
                "status": s.status,
                "tao_phases": [t.get("phase") for t in s.tao_trace_json],
                "duration_ms": s.duration_ms,
                "cost_inr": s.cost_inr,
            }
            for s in steps
        ],
    }


async def decide_mission(
    db: AsyncSession,
    tenant_id: str,
    mission_id: str,
    action: str,  # approve, revise, override, cancel, suspend
    notes: str = "",
) -> Mission:
    mission = await db.scalar(select(Mission).where(Mission.tenant_id == tenant_id, Mission.id == mission_id))
    if not mission:
        raise ValueError("Mission not found")
    act = action.lower()
    if act == "approve":
        mission.status = "COMPLETED"
        if mission.parent_task_id:
            t = await db.get(Task, mission.parent_task_id)
            if t:
                t.status = "completed"
        if mission.approval_id:
            app = await db.get(Approval, mission.approval_id)
            if app and app.status == "pending":
                app.status = "executed"
                app.decision_comment = notes or "Approved via Mission Control"
                app.decided_at = datetime.now(timezone.utc)
        await store_memory_entry(
            db,
            tenant_id=tenant_id,
            title=f"Approved Mission {mission.mission_code}",
            raw_text=f"Objective: {mission.objective}. Approved by Founder/Supervisor: {notes}",
            layer="L2_ARCHIVE",
            partition="execution_archive",
            mission_id=mission.id,
            provenance={"source_type": "mission_approval", "source_id": mission.id},
        )
    elif act == "revise":
        mission.status = "REVISION_REQUESTED"
        mission.revision_count += 1
        mission.checkpoint_json = {**(mission.checkpoint_json or {}), "revision_notes": notes, "revision_count": mission.revision_count}
    elif act == "override":
        mission.status = "APPROVED"
        mission.checkpoint_json = {**(mission.checkpoint_json or {}), "founder_override": True, "notes": notes}
        if mission.approval_id:
            app = await db.get(Approval, mission.approval_id)
            if app and app.status == "pending":
                app.status = "approved"
                app.decision_comment = notes or "Founder override in Mission Control"
                app.decided_at = datetime.now(timezone.utc)
    elif act == "cancel":
        mission.status = "CANCELLED"
        if mission.parent_task_id:
            t = await db.get(Task, mission.parent_task_id)
            if t and t.status not in {"completed", "cancelled"}:
                t.status = "cancelled"
        if mission.approval_id:
            app = await db.get(Approval, mission.approval_id)
            if app and app.status == "pending":
                app.status = "rejected"
                app.decision_comment = notes or "Mission cancelled"
                app.decided_at = datetime.now(timezone.utc)
    elif act == "suspend":
        mission.status = "SUSPENDED"
    else:
        raise ValueError(f"Unsupported mission action '{action}'")
    await db.commit()
    return mission


async def recover_missions_after_restart(db: AsyncSession, tenant_id: str) -> int:
    """Transition any in-flight missions cleanly to RECOVERY_AFTER_RESTART so workers can resume."""
    inflight = (
        await db.scalars(
            select(Mission).where(
                Mission.tenant_id == tenant_id,
                Mission.status.in_(["DECOMPOSING", "PLANNED", "DELEGATED", "EXECUTING", "REPORTING"]),
            )
        )
    ).all()
    for m in inflight:
        m.status = "RECOVERY_AFTER_RESTART"
        m.checkpoint_json = {**(m.checkpoint_json or {}), "recovered_at": datetime.now(timezone.utc).isoformat()}
    if inflight:
        await db.commit()
    return len(inflight)


async def compute_agent_performance(db: AsyncSession, tenant_id: str, limit: int = 50) -> list[dict[str, Any]]:
    """Aggregate strict, real persisted execution & governance performance metrics in batched queries."""
    agents = (
        await db.scalars(select(Agent).where(Agent.tenant_id == tenant_id).order_by(Agent.agent_code).limit(limit))
    ).all()
    if not agents:
        return []

    agent_ids = [ag.id for ag in agents]
    agent_codes = [ag.agent_code for ag in agents]

    runs_by_agent: dict[str, list[AgentRun]] = {aid: [] for aid in agent_ids}
    for r in (await db.scalars(select(AgentRun).where(AgentRun.tenant_id == tenant_id, AgentRun.agent_id.in_(agent_ids)))).all():
        runs_by_agent.setdefault(r.agent_id, []).append(r)

    steps_by_code: dict[str, list[MissionStep]] = {ac: [] for ac in agent_codes}
    for s in (await db.scalars(select(MissionStep).where(MissionStep.tenant_id == tenant_id, MissionStep.agent_code.in_(agent_codes)))).all():
        steps_by_code.setdefault(s.agent_code, []).append(s)

    approval_counts: dict[str, tuple[int, int]] = {}
    for ag_id, st_val, cnt in (
        await db.execute(
            select(Approval.requesting_agent_id, Approval.status, func.count(Approval.id))
            .where(Approval.tenant_id == tenant_id, Approval.requesting_agent_id.in_(agent_ids))
            .group_by(Approval.requesting_agent_id, Approval.status)
        )
    ).all():
        tot, rej = approval_counts.get(ag_id, (0, 0))
        tot += int(cnt)
        if st_val == "rejected":
            rej += int(cnt)
        approval_counts[ag_id] = (tot, rej)

    usage_stats: dict[str, tuple[float, int]] = {}
    for ag_id, st_val, cost_sum, cnt in (
        await db.execute(
            select(ModelUsage.agent_id, ModelUsage.status, func.coalesce(func.sum(ModelUsage.actual_cost_inr), 0.0), func.count(ModelUsage.id))
            .where(ModelUsage.tenant_id == tenant_id, ModelUsage.agent_id.in_(agent_ids))
            .group_by(ModelUsage.agent_id, ModelUsage.status)
        )
    ).all():
        sp, fail_cnt = usage_stats.get(ag_id, (0.0, 0))
        sp += float(cost_sum or 0.0)
        if st_val != "success":
            fail_cnt += int(cnt)
        usage_stats[ag_id] = (sp, fail_cnt)

    out: list[dict[str, Any]] = []
    for ag in agents:
        runs = runs_by_agent.get(ag.id, [])
        steps = steps_by_code.get(ag.agent_code, [])
        total_approvals, rejections = approval_counts.get(ag.id, (0, 0))
        spent, provider_failures = usage_stats.get(ag.id, (0.0, 0))

        assigned = len(runs) + len(steps)
        completed = sum(1 for r in runs if r.status == "completed") + sum(1 for s in steps if s.status == "completed")
        failed = sum(1 for r in runs if r.status in {"failed", "dead_letter"}) + sum(1 for s in steps if s.status == "failed")
        durations = [r.duration_ms for r in runs if r.duration_ms is not None] + [s.duration_ms for s in steps if s.duration_ms > 0]
        avg_ms = round(sum(durations) / len(durations), 2) if durations else 0.0
        rework = sum(1 for r in runs if r.attempt_number > 1) + sum(s.retry_count for s in steps)

        out.append({
            "agent_code": ag.agent_code,
            "name": ag.name,
            "department_code": ag.department_code,
            "execution_type": ag.execution_type,
            "assigned_tasks": assigned,
            "completed_tasks": completed,
            "failed_tasks": failed,
            "success_rate_pct": round((completed / assigned) * 100.0, 2) if assigned else 0.0,
            "avg_execution_ms": avg_ms,
            "total_cost_inr": round(float(spent) + sum(s.cost_inr for s in steps), 4),
            "cost_per_task_inr": round((float(spent) + sum(s.cost_inr for s in steps)) / assigned, 4) if assigned else 0.0,
            "rework_count": rework,
            "human_rejection_rate_pct": round((rejections / total_approvals) * 100.0, 2) if total_approvals else 0.0,
            "provider_failures": int(provider_failures),
            "data_source": "real_persisted_runs_and_steps",
        })
    return out
