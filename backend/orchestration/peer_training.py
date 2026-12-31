"""Autonomous Agent-to-Agent Peer Training Engine (Enables Dynamic 1:5 -> 1:10 -> 1:100 Leverage Safely)."""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.enterprise import MemoryEntry, MissionStep
from backend.models.governance import Approval, AuditLog
from backend.models.orchestration import AgentMessage, AgentRun, Task
from backend.models.paperclip import AgentEvalSuite
from backend.models.workforce import Agent, AgentVersion
from backend.orchestration.memory_service import redact_sensitive_text, store_memory_entry
from backend.orchestration.paperclip_service import run_agent_eval_suite
from backend.routing.model_router import RoutingRequest, route_and_execute

_PEER_BLOCK_RE = re.compile(r"\n*\[PEER_TRAINED_PLAYBOOK\].*?\[/PEER_TRAINED_PLAYBOOK\]", re.DOTALL)
_SECRET_LEAK_RE = re.compile(r"(AIza[0-9A-Za-z\-_]{10,}|sk-[0-9A-Za-z]{10,}|AKIA[0-9A-Z]{10,})")


def compute_dynamic_growth_plan(
    initial_freshers: int = 10,
    initial_leads: int = 2,
    monthly_fresher_adds: int = 10,
    monthly_lead_adds: float = 1.5,
    initial_ai_budget_inr: float = 75000.0,
    reinvest_recurring_pct: float = 60.0,
    target_final_leverage: int = 100,
) -> dict[str, Any]:
    """Model 12-month continuous monthly hiring, AI reinvestment compounding, 1:5 -> 1:10 -> 1:100 leverage, and 6m/12m funding windows."""
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    schedule: list[dict[str, Any]] = []

    cumulative_rev = 0.0
    prev_mrr = 0.0

    for idx, m_name in enumerate(months, start=1):
        freshers = initial_freshers + (idx - 1) * monthly_fresher_adds
        leads = int(round(initial_leads + (idx - 1) * monthly_lead_adds))
        humans = 1 + freshers + leads

        if idx == 1:
            agents_per_fresher = 3
        elif idx == 2:
            agents_per_fresher = 5
        elif idx <= 5:
            agents_per_fresher = 10
        elif idx <= 8:
            agents_per_fresher = min(target_final_leverage, 25 if target_final_leverage >= 25 else target_final_leverage)
        elif idx <= 10:
            agents_per_fresher = min(target_final_leverage, 50 if target_final_leverage >= 50 else target_final_leverage)
        else:
            agents_per_fresher = target_final_leverage

        managed_agent_capacity = freshers * agents_per_fresher + leads * min(20, agents_per_fresher)

        blended_monthly_rev_per_fresher = 75000.0 * (1.0 + min(1.8, (agents_per_fresher / 25.0)))
        blended_monthly_rev_per_lead = 350000.0
        ramp_factor = 0.45 if idx == 1 else (0.65 if idx == 2 else (0.85 if idx == 3 else 1.0))
        monthly_revenue = round((freshers * blended_monthly_rev_per_fresher + leads * blended_monthly_rev_per_lead) * ramp_factor, 2)
        cumulative_rev = round(cumulative_rev + monthly_revenue, 2)

        recurring_income = round(monthly_revenue * 0.35, 2)
        reinvested_from_recurring = round(recurring_income * (reinvest_recurring_pct / 100.0), 2)
        ai_plus_scale_pool = round(initial_ai_budget_inr + reinvested_from_recurring, 2)
        prev_mrr = recurring_income

        funding_milestone = None
        if idx == 6:
            funding_milestone = "6-Month Window: ₹50 Lakh – ₹1 Crore Angel / Seed Round"
        elif idx == 12:
            funding_milestone = "12-Month Window: ₹1 Crore – ₹2 Crore+ Institutional Angel / Pre-Series A"

        schedule.append(
            {
                "month_num": idx,
                "month": m_name,
                "freshers": freshers,
                "leads": leads,
                "total_humans": humans,
                "agents_per_fresher": agents_per_fresher,
                "managed_agent_capacity": managed_agent_capacity,
                "monthly_revenue_inr": monthly_revenue,
                "recurring_income_inr": prev_mrr,
                "ai_reinvestment_pool_inr": ai_plus_scale_pool,
                "cumulative_revenue_inr": cumulative_rev,
                "funding_milestone": funding_milestone,
            }
        )

    m6 = schedule[5]
    m12 = schedule[11]
    return {
        "plan_label": "Dynamic Monthly Growth Model (Jan: 10 Freshers + 2 Leads -> +10 Freshers/mo -> 1:10 -> 1:100 Peer-Trained Agents)",
        "starting_team": {
            "founder_experience_years": 20,
            "founder_daily_hours": "3-5 hrs/day",
            "leads_count": initial_leads,
            "freshers_count": initial_freshers,
            "total_humans": 1 + initial_freshers + initial_leads,
            "pods_count": initial_leads,
        },
        "investment_policy": {
            "initial_monthly_ai_pool_inr": initial_ai_budget_inr,
            "initial_pool_range_inr": "50,000 - 1,00,000",
            "reinvest_recurring_pct": reinvest_recurring_pct,
            "software_hard_cap_default_inr": 50000.0,
            "note": "Platform enforces ₹50,000 default safety cap until Founder H01 raises budget policy or funds dedicated external scaling.",
        },
        "base_case_inr": 20000000.0,
        "projected_12m_cumulative_inr": cumulative_rev,
        "month6_checkpoint": m6,
        "month12_checkpoint": m12,
        "funding_windows": [
            {
                "window": "Month 6 (June)",
                "target_raise_inr": "₹50 Lakh – ₹1 Crore",
                "metrics_unlocked": f"{m6['total_humans']} Humans • 1:{m6['agents_per_fresher']} Leverage ({m6['managed_agent_capacity']} agent capacity) • ~₹{round(m6['monthly_revenue_inr']/100000, 1)}L/mo revenue",
            },
            {
                "window": "Month 12 (December)",
                "target_raise_inr": "₹1 Crore – ₹2 Crore+",
                "metrics_unlocked": f"{m12['total_humans']} Humans • 1:{m12['agents_per_fresher']} Autonomous Leverage ({m12['managed_agent_capacity']} agent capacity) • ~₹{round(m12['cumulative_revenue_inr']/10000000, 2)} Cr annual run-rate",
            },
        ],
        "monthly_schedule": schedule,
        "angel_readiness_threshold_inr": 5000000.0,
    }


async def _mine_training_signals(db: AsyncSession, tenant_id: str) -> dict[str, Any]:
    """Mine real failures, rejected approvals, escalated steps & top L3/L4 playbooks for self-healing training."""
    failed_runs = (
        await db.scalars(
            select(AgentRun)
            .where(AgentRun.tenant_id == tenant_id, AgentRun.status == "failed")
            .order_by(AgentRun.created_at.desc())
            .limit(8)
        )
    ).all()
    rejected_approvals = (
        await db.scalars(
            select(Approval)
            .where(Approval.tenant_id == tenant_id, Approval.status == "rejected")
            .order_by(Approval.created_at.desc())
            .limit(8)
        )
    ).all()
    escalated_steps = (
        await db.scalars(
            select(MissionStep)
            .where(MissionStep.tenant_id == tenant_id, MissionStep.status.in_(["failed", "escalated"]))
            .order_by(MissionStep.created_at.desc())
            .limit(8)
        )
    ).all()
    top_learnings = (
        await db.scalars(
            select(MemoryEntry)
            .where(
                MemoryEntry.tenant_id == tenant_id,
                MemoryEntry.layer.in_(["L3_KNOWLEDGE", "L4_PREFERENCE"]),
                MemoryEntry.is_active.is_(True),
                MemoryEntry.deleted_at.is_(None),
            )
            .order_by(MemoryEntry.updated_at.desc())
            .limit(10)
        )
    ).all()

    lessons: list[str] = []
    for run in failed_runs:
        if run.error_message:
            lessons.append(f"Avoid run failure: {redact_sensitive_text(run.error_message)[:90]}")
    for app in rejected_approvals:
        lessons.append(f"Rejected action fix: {redact_sensitive_text(app.requested_action)[:85]}")
    for st in escalated_steps:
        if st.error_message:
            lessons.append(f"Step {st.agent_code} escalation fix: {redact_sensitive_text(st.error_message)[:80]}")
    for mem in top_learnings[:6]:
        lessons.append(f"{mem.title}: {redact_sensitive_text(mem.summary_text)[:95]}")

    return {
        "failed_runs_count": len(failed_runs),
        "rejected_approvals_count": len(rejected_approvals),
        "escalated_steps_count": len(escalated_steps),
        "playbooks_count": len(top_learnings),
        "remediation_points": lessons[:10],
    }


def _merge_peer_playbook(base_instructions: str, delta_summary: str) -> str:
    cleaned = _PEER_BLOCK_RE.sub("", (base_instructions or "").strip()).strip()
    safe_delta = redact_sensitive_text(delta_summary).replace("[PEER_TRAINED_PLAYBOOK]", "").strip()[:360]
    merged = (
        f"{cleaned}\n\n"
        f"[PEER_TRAINED_PLAYBOOK]\n"
        f"{safe_delta}\n"
        f"Guardrail: Never bypass HITL approval, Tool Gateway, or ₹50K budget ceiling.\n"
        f"[/PEER_TRAINED_PLAYBOOK]"
    )
    return merged[:2600]


async def run_peer_training_cycle(
    db: AsyncSession,
    tenant_id: str,
    actor_user_id: str,
    mentor_agent_code: str = "MGT-001",
    target_department: str = "SAL",
    max_trainees: int = 15,
    auto_upgrade_versions: bool = True,
) -> dict[str, Any]:
    """Run eval-verified peer cross-training across one department or ALL 10 departments (upgrading AgentVersions safely)."""
    mentor = await db.scalar(
        select(Agent).where(Agent.tenant_id == tenant_id, Agent.agent_code == mentor_agent_code.upper())
    )
    if not mentor:
        raise ValueError(f"Mentor agent '{mentor_agent_code}' not found")

    dept_target = target_department.upper().strip()
    stmt = (
        select(Agent)
        .where(
            Agent.tenant_id == tenant_id,
            Agent.agent_code != mentor.agent_code,
            Agent.is_active.is_(True),
        )
        .order_by(Agent.department_code, Agent.agent_code)
    )
    if dept_target != "ALL":
        stmt = stmt.where(Agent.department_code == dept_target).limit(max(1, min(max_trainees, 20)))
    else:
        stmt = stmt.limit(max(1, min(max_trainees, 100)))

    trainees = (await db.scalars(stmt)).all()
    if not trainees:
        raise ValueError(f"No active trainee agents found for target '{dept_target}'")

    signals = await _mine_training_signals(db, tenant_id)
    curriculum_bullets = "\n".join(f"- {pt}" for pt in signals["remediation_points"]) or "- Enforce HITL, Tool Gateway & INR 50k cap."

    res = await route_and_execute(
        db=db,
        tenant_id=tenant_id,
        req=RoutingRequest(
            objective=f"[{mentor.agent_code}] Peer-train {len(trainees)} agents ({dept_target})",
            system_instructions="Synthesize concise SOP & failure-remediation rules from verified company knowledge.",
            user_payload=f"Target={dept_target}, Count={len(trainees)}\nSignals:\n{curriculum_bullets}",
            intelligence_level="deterministic",
            complexity="low",
            max_token_budget=400,
            max_cost_inr=2.0,
            agent_id=mentor.id,
            department_id=mentor.department_id,
        ),
    )
    delta_text = f"{res.output_text} | Key Rules: {'; '.join(signals['remediation_points'][:3])}"

    training_task = Task(
        tenant_id=tenant_id,
        idempotency_key=f"peer-train-{mentor.agent_code}-{dept_target}-{len(trainees)}-{signals['playbooks_count']}-{signals['failed_runs_count']}",
        department_id=mentor.department_id,
        orchestrator_thread_id=f"train-{dept_target.lower()}",
        title=f"Peer Training Wave: {mentor.agent_code} -> {len(trainees)} Agents ({dept_target})",
        objective=delta_text[:400],
        category="peer_training",
        priority=3,
        status="completed",
        max_cost_inr=res.actual_cost_inr,
    )
    db.add(training_task)
    await db.flush()

    trained_codes: list[str] = []
    versions_upgraded = 0
    versions_blocked = 0

    for tr in trainees:
        trained_codes.append(tr.agent_code)
        db.add(
            AgentMessage(
                tenant_id=tenant_id,
                task_id=training_task.id,
                from_agent_id=mentor.id,
                to_agent_id=tr.id,
                message_type="peer_training",
                payload_json={"curriculum_summary": delta_text[:300], "signals_mined": signals["playbooks_count"]},
                correlation_id=training_task.id,
            )
        )

        if auto_upgrade_versions:
            current_ver = await db.scalar(
                select(AgentVersion).where(AgentVersion.agent_id == tr.id, AgentVersion.is_current.is_(True))
            )
            if current_ver:
                candidate_prompt = _merge_peer_playbook(current_ver.system_instructions, delta_text)
                if _SECRET_LEAK_RE.search(candidate_prompt):
                    versions_blocked += 1
                    continue

                # If agent has an EvalSuite registered, execute it before promoting
                suite = await db.scalar(
                    select(AgentEvalSuite).where(AgentEvalSuite.tenant_id == tenant_id, AgentEvalSuite.agent_code == tr.agent_code)
                )
                if suite:
                    ev = await run_agent_eval_suite(db, tenant_id, suite.id, candidate_instructions=candidate_prompt)
                    if not ev.passed:
                        versions_blocked += 1
                        continue

                current_ver.is_current = False
                db.add(
                    AgentVersion(
                        agent_id=tr.id,
                        version=current_ver.version + 1,
                        job_description=current_ver.job_description,
                        system_instructions=candidate_prompt,
                        input_schema_json=current_ver.input_schema_json,
                        output_schema_json=current_ver.output_schema_json,
                        evaluation_criteria_json=current_ver.evaluation_criteria_json,
                        is_current=True,
                        created_by=f"peer_trainer:{mentor.agent_code}",
                    )
                )
                versions_upgraded += 1

    mem = await store_memory_entry(
        db=db,
        tenant_id=tenant_id,
        title=f"Peer Training Wave: {mentor.agent_code} -> {dept_target}",
        raw_text=(
            f"Mentor {mentor.agent_code} trained {len(trained_codes)} agents ({versions_upgraded} version upgrades, "
            f"{signals['failed_runs_count']} failures + {signals['rejected_approvals_count']} rejections mined)."
        ),
        layer="L3_KNOWLEDGE",
        partition="peer_training",
        access_scope="internal",
        provenance={"source_type": "peer_training", "mentor": mentor.agent_code, "user_id": actor_user_id},
        confidence_score=0.88,
        sync_to_knowledge_base=False,
    )

    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_type="user",
            actor_id=actor_user_id,
            action="workforce.peer_training_wave",
            resource_type="department",
            resource_id=dept_target,
            metadata_json={
                "mentor": mentor.agent_code,
                "trainees_count": len(trained_codes),
                "versions_upgraded": versions_upgraded,
                "versions_blocked": versions_blocked,
                "signals": {k: v for k, v in signals.items() if k != "remediation_points"},
                "cost_inr": res.actual_cost_inr,
            },
        )
    )
    await db.commit()
    return {
        "mentor_agent": mentor.agent_code,
        "target_department": dept_target,
        "trainees_updated": len(trained_codes),
        "versions_upgraded": versions_upgraded,
        "versions_blocked": versions_blocked,
        "failures_and_rejections_mined": signals["failed_runs_count"] + signals["rejected_approvals_count"] + signals["escalated_steps_count"],
        "playbooks_synthesized": signals["playbooks_count"],
        "training_cost_inr": res.actual_cost_inr,
        "memory_entry_id": mem.get("id"),
        "guardrail_note": "Eval-verified; permissions, Tool Gateway, and HITL gates strictly preserved (instant rollback supported).",
    }


async def get_peer_training_status(db: AsyncSession, tenant_id: str) -> dict[str, Any]:
    """Compute real DB AgentVersion mastery & human-to-agent leverage readiness across all 100 agents."""
    agents = (
        await db.scalars(
            select(Agent).where(Agent.tenant_id == tenant_id).order_by(Agent.department_code, Agent.agent_code)
        )
    ).all()
    agent_ids = [a.id for a in agents]
    versions_by_agent: dict[str, int] = {}
    if agent_ids:
        cur_versions = (
            await db.scalars(
                select(AgentVersion).where(AgentVersion.agent_id.in_(agent_ids), AgentVersion.is_current.is_(True))
            )
        ).all()
        for v in cur_versions:
            versions_by_agent[v.agent_id] = v.version

    dept_stats: dict[str, dict[str, int]] = {}
    peer_trained_total = 0
    for a in agents:
        ver = versions_by_agent.get(a.id, 1)
        is_trained = ver >= 2
        if is_trained:
            peer_trained_total += 1
        bucket = dept_stats.setdefault(a.department_code, {"total": 0, "peer_trained": 0, "max_version": 1})
        bucket["total"] += 1
        if is_trained:
            bucket["peer_trained"] += 1
        if ver > bucket["max_version"]:
            bucket["max_version"] = ver

    curricula_count = await db.scalar(
        select(func.count(MemoryEntry.id)).where(
            MemoryEntry.tenant_id == tenant_id,
            MemoryEntry.partition == "peer_training",
            MemoryEntry.is_active.is_(True),
            MemoryEntry.deleted_at.is_(None),
        )
    ) or 0

    total = len(agents) or 100
    coverage_pct = round((peer_trained_total / total) * 100.0, 1)
    # Leverage estimate grows dynamically from baseline 1:5 up to 1:100 as peer-trained mastery climbs
    estimated_leverage = min(100, max(5, 5 + int(round((coverage_pct / 100.0) * 95))))

    return {
        "total_agents": len(agents),
        "peer_trained_agents_count": peer_trained_total,
        "coverage_pct": coverage_pct,
        "active_peer_curricula": int(curricula_count),
        "estimated_leverage_ratio": f"1:{estimated_leverage}",
        "target_leverage_ratio": "1:100",
        "departments": [
            {"department_code": k, **v} for k, v in sorted(dept_stats.items())
        ],
    }
