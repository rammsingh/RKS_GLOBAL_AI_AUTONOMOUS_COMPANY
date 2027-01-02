"""Human-in-the-Loop (HITL) Approval Engine enforcing mandatory execution gates."""

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.governance import Approval, ApprovalHistory, AuditLog, Notification
from backend.models.orchestration import AgentRun, Task
from backend.models.workforce import Agent

MANDATORY_APPROVAL_CATEGORIES: dict[str, tuple[str, str]] = {
    "external_email": ("medium", "H03"),
    "whatsapp_outbound": ("high", "H09"),
    "social_publish": ("medium", "H04"),
    "client_proposal": ("high", "H03"),
    "quotation_commitment": ("high", "H03"),
    "discount_approval": ("high", "H01"),
    "pricing_commitment": ("high", "H01"),
    "contract": ("critical", "H01"),
    "mission_approval": ("high", "H01"),
    "revenue_target_change": ("high", "H01"),
    "offer_pricing_change": ("high", "H01"),
    "payment_or_refund": ("critical", "H08"),
    "statutory_filing": ("critical", "H08"),
    "opc_legal_change": ("critical", "H01"),
    "product_launch_investment": ("high", "H01"),
    "hr_jd_publish": ("medium", "H10"),
    "hr_panel_decision": ("high", "H10"),
    "offer_letter_issue": ("high", "H10"),
    "cli_harness_merge": ("high", "H06"),
    "tool_gateway_execution": ("high", "H02"),
    "production_deploy": ("critical", "H06"),
    "data_export": ("high", "H05"),
    "destructive_db": ("critical", "H05"),
}


async def create_approval_request(
    db: AsyncSession,
    tenant_id: str,
    requesting_agent: Agent,
    requested_action: str,
    action_category: str,
    business_reason: str,
    supporting_data: dict[str, Any],
    estimated_cost_inr: float = 0.0,
    task_id: str | None = None,
    agent_run_id: str | None = None,
) -> Approval:
    risk_level, default_seat = MANDATORY_APPROVAL_CATEGORIES.get(
        action_category, ("high", requesting_agent.supervisor_seat_code or "H01")
    )
    approval = Approval(
        tenant_id=tenant_id,
        task_id=task_id,
        agent_run_id=agent_run_id,
        requesting_agent_id=requesting_agent.id,
        requested_action=requested_action,
        action_category=action_category,
        business_reason=business_reason,
        supporting_data_json=supporting_data,
        estimated_cost_inr=estimated_cost_inr,
        risk_level=risk_level,
        assigned_seat_code=default_seat,
        status="pending",
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db.add(approval)
    await db.flush()

    if task_id:
        task = await db.get(Task, task_id)
        if task:
            task.status = "waiting_approval"
    if agent_run_id:
        run = await db.get(AgentRun, agent_run_id)
        if run:
            run.status = "waiting_approval"

    db.add(
        Notification(
            tenant_id=tenant_id,
            seat_code=default_seat,
            title=f"Approval Required ({risk_level.upper()}): {requested_action}",
            body=f"Agent {requesting_agent.agent_code} requested {action_category}: {business_reason}",
        )
    )
    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_type="agent",
            actor_id=requesting_agent.agent_code,
            action="approval_requested",
            resource_type="approval",
            resource_id=approval.id,
            metadata_json={"action_category": action_category, "risk_level": risk_level},
        )
    )
    await db.flush()
    return approval


async def decide_approval(
    db: AsyncSession,
    approval_id: str,
    decider_user_id: str,
    decider_seats: list[str],
    is_founder: bool,
    decision: str,
    comment: str = "",
) -> Approval:
    if decision not in {"approved", "rejected"}:
        raise ValueError("Decision must be 'approved' or 'rejected'")

    approval = await db.get(Approval, approval_id)
    if not approval:
        raise ValueError("Approval record not found")
    if approval.status != "pending":
        raise ValueError(f"Approval already finalized with status={approval.status}")

    # Enforce seat authority (Founder H01 can decide any; critical actions require H01 or assigned seat)
    if not is_founder and "H01" not in decider_seats:
        if approval.risk_level == "critical":
            raise PermissionError("Critical approvals require Founder (H01) authorization.")
        if approval.assigned_seat_code not in decider_seats:
            raise PermissionError(
                f"Requires seat {approval.assigned_seat_code} or H01; user holds {decider_seats}."
            )

    now = datetime.now(timezone.utc)
    approval.status = decision
    approval.decided_by_user_id = decider_user_id
    approval.decided_at = now
    approval.decision_comment = comment

    db.add(
        ApprovalHistory(
            approval_id=approval.id,
            actor_user_id=decider_user_id,
            decision=decision,
            comment=comment,
            decided_at=now,
        )
    )
    db.add(
        AuditLog(
            tenant_id=approval.tenant_id,
            actor_type="user",
            actor_id=decider_user_id,
            action=f"approval_{decision}",
            resource_type="approval",
            resource_id=approval.id,
            metadata_json={"action_category": approval.action_category, "comment": comment},
        )
    )

    if approval.task_id:
        task = await db.get(Task, approval.task_id)
        if task:
            task.status = "queued" if decision == "approved" else "cancelled"

    await db.flush()
    return approval


async def assert_approved_at_execution(db: AsyncSession, approval_id: str | None) -> Approval:
    """Backend execution gate: an agent may NEVER execute restricted action without verified human approval or during emergency stop."""
    if not approval_id:
        raise PermissionError("Restricted action blocked: missing approval_id.")
    approval = await db.scalar(select(Approval).where(Approval.id == approval_id))
    if not approval:
        raise PermissionError("Restricted action blocked: approval record not found.")

    from backend.budgeting.service import current_billing_month
    from backend.models.governance import BudgetPolicy
    from backend.models.identity import SystemSetting

    kill_setting = await db.scalar(
        select(SystemSetting).where(
            SystemSetting.tenant_id == approval.tenant_id,
            SystemSetting.key == "global_kill_switch",
        )
    )
    policy = await db.scalar(
        select(BudgetPolicy).where(
            BudgetPolicy.tenant_id == approval.tenant_id,
            BudgetPolicy.billing_month == current_billing_month(),
        )
    )
    if (kill_setting and bool((kill_setting.value_json or {}).get("enabled", False))) or (
        policy and policy.emergency_stop_active
    ):
        raise PermissionError("Execution blocked: Global Emergency Stop kill switch is ACTIVE.")

    if approval.status != "approved" or not approval.decided_by_user_id:
        raise PermissionError(
            f"Restricted action blocked: approval status is '{approval.status}', not 'approved'."
        )
    return approval
