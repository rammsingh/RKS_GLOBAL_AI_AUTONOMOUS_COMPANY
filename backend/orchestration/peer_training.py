"""Controlled Agent-to-Agent Peer Training Engine (Enables 1:5 -> 1:10 -> 1:100 Human-to-Agent Leverage)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.enterprise import MemoryEntry
from backend.models.governance import AuditLog
from backend.models.orchestration import AgentMessage, Task
from backend.models.workforce import Agent
from backend.orchestration.memory_service import store_memory_entry
from backend.routing.model_router import RoutingRequest, route_and_execute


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
        humans = 1 + freshers + leads  # Founder (20y) + Leads (5-10y) + Freshers

        # Ramp ratio: M1 1:3 (inside 1-5), M2 1:5, M3-M5 1:10 target, M6-M12 auto-training scale 1:20 -> 1:100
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

        # Conservative revenue capacity model per human (boosted modestly by agent leverage efficiency, realistic India+Global blended)
        blended_monthly_rev_per_fresher = 75000.0 * (1.0 + min(1.8, (agents_per_fresher / 25.0)))
        blended_monthly_rev_per_lead = 350000.0
        # Ramp realization curve in M1-M3 as new freshers onboard and pipeline converts
        ramp_factor = 0.45 if idx == 1 else (0.65 if idx == 2 else (0.85 if idx == 3 else 1.0))
        monthly_revenue = round((freshers * blended_monthly_rev_per_fresher + leads * blended_monthly_rev_per_lead) * ramp_factor, 2)
        cumulative_rev = round(cumulative_rev + monthly_revenue, 2)

        # Assume 35% of monthly revenue transitions into recurring retainers (OFFER-04/05 & ENG-02)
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


async def run_peer_training_cycle(
    db: AsyncSession,
    tenant_id: str,
    actor_user_id: str,
    mentor_agent_code: str = "MGT-001",
    target_department: str = "SAL",
    max_trainees: int = 10,
) -> dict[str, Any]:
    """Safe bounded agent-to-agent knowledge & SOP cross-training cycle (preserves RBAC, HITL, and Eval thresholds)."""
    mentor = await db.scalar(
        select(Agent).where(Agent.tenant_id == tenant_id, Agent.agent_code == mentor_agent_code.upper())
    )
    if not mentor:
        raise ValueError(f"Mentor agent '{mentor_agent_code}' not found")

    trainees = (
        await db.scalars(
            select(Agent)
            .where(
                Agent.tenant_id == tenant_id,
                Agent.department_code == target_department.upper(),
                Agent.agent_code != mentor.agent_code,
                Agent.is_active.is_(True),
            )
            .order_by(Agent.agent_code)
            .limit(max(1, min(max_trainees, 15)))
        )
    ).all()
    if not trainees:
        raise ValueError(f"No active trainee agents found in department '{target_department}'")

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
            .limit(8)
        )
    ).all()
    playbook_digest = "\n".join(f"- {m.title}: {m.summary_text[:120]}" for m in top_learnings) or "- Follow HITL & ₹50K cost guardrails."

    res = await route_and_execute(
        db=db,
        tenant_id=tenant_id,
        req=RoutingRequest(
            objective=f"[{mentor.agent_code}] Distill peer-training curriculum for {target_department.upper()} cohort",
            system_instructions="Distill concise SOP guidance from verified company playbooks for junior specialist agents.",
            user_payload=f"Department={target_department.upper()}, Cohort={[t.agent_code for t in trainees]}\nPlaybooks:\n{playbook_digest}",
            intelligence_level="deterministic",
            complexity="low",
            max_token_budget=400,
            max_cost_inr=2.0,
            agent_id=mentor.id,
            department_id=mentor.department_id,
        ),
    )

    training_task = Task(
        tenant_id=tenant_id,
        idempotency_key=f"peer-train-{mentor.agent_code}-{target_department.upper()}-{len(trainees)}-{len(top_learnings)}",
        department_id=mentor.department_id,
        orchestrator_thread_id=f"train-{target_department.lower()}",
        title=f"Peer Training: {mentor.agent_code} -> {len(trainees)} {target_department.upper()} Agents",
        objective=res.output_text[:400],
        category="peer_training",
        priority=3,
        status="completed",
        max_cost_inr=res.actual_cost_inr,
    )
    db.add(training_task)
    await db.flush()

    trained_codes: list[str] = []
    for tr in trainees:
        trained_codes.append(tr.agent_code)
        db.add(
            AgentMessage(
                tenant_id=tenant_id,
                task_id=training_task.id,
                from_agent_id=mentor.id,
                to_agent_id=tr.id,
                message_type="peer_training",
                payload_json={"curriculum_summary": res.output_text[:300], "source_playbooks": len(top_learnings)},
                correlation_id=training_task.id,
            )
        )

    mem = await store_memory_entry(
        db=db,
        tenant_id=tenant_id,
        title=f"Peer Training Cohort: {mentor.agent_code} -> {target_department.upper()}",
        raw_text=f"Mentor {mentor.agent_code} distilled {len(top_learnings)} L3/L4 playbooks for {trained_codes}. Summary: {res.output_text}",
        layer="L3_KNOWLEDGE",
        partition="peer_training",
        access_scope="internal",
        provenance={"source_type": "peer_training", "mentor": mentor.agent_code, "user_id": actor_user_id},
        confidence_score=0.82,
        sync_to_knowledge_base=False,
    )

    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_type="user",
            actor_id=actor_user_id,
            action="workforce.peer_training_cycle",
            resource_type="department",
            resource_id=target_department.upper(),
            metadata_json={
                "mentor": mentor.agent_code,
                "trainees_count": len(trained_codes),
                "trainees": trained_codes,
                "cost_inr": res.actual_cost_inr,
            },
        )
    )
    await db.commit()
    return {
        "mentor_agent": mentor.agent_code,
        "target_department": target_department.upper(),
        "trainees_updated": len(trained_codes),
        "trainee_codes": trained_codes,
        "playbooks_synthesized": len(top_learnings),
        "training_cost_inr": res.actual_cost_inr,
        "memory_entry_id": mem.get("id"),
        "guardrail_note": "Permissions, Tool Gateway, and HITL approval rules preserved (no privilege escalation).",
    }
