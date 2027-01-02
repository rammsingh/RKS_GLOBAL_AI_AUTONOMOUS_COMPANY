"""Budget, Model Router, Integrations, Audit, Emergency Controls & Live Executive Dashboard."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.schemas import BudgetOverrideRequest, EmergencyStopRequest
from backend.budgeting.service import _get_or_create_policy, current_billing_month, get_budget_status
from backend.core.database import get_db
from backend.integrations.adapters import check_integration_health
from backend.models.business import BusinessLead, Proposal
from backend.models.commercial import Expense, Quotation
from backend.models.governance import (
    Approval,
    AuditLog,
    CostLedger,
    Incident,
    Integration,
    ModelProvider,
    ModelUsage,
)
from backend.models.identity import Department, Role, SystemSetting, User, UserRole
from backend.models.operations import SupportTicket
from backend.models.orchestration import AgentRun, Task
from backend.models.workforce import Agent
from backend.security.rbac import AuthenticatedPrincipal, require_permission, require_seats

router = APIRouter(prefix="/api/v1", tags=["Budget, Models, Integrations, Audit & Executive KPIs"])


@router.get("/dashboard/executive")
async def get_executive_dashboard(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    """Real database-backed executive metrics (zero hardcoded statistics)."""
    tid = principal.tenant_id
    total_agents = await db.scalar(select(func.count(Agent.id)).where(Agent.tenant_id == tid)) or 0
    active_agents = await db.scalar(select(func.count(Agent.id)).where(Agent.tenant_id == tid, Agent.status == "active")) or 0
    idle_agents = await db.scalar(select(func.count(Agent.id)).where(Agent.tenant_id == tid, Agent.status == "idle")) or 0
    failed_runs = await db.scalar(select(func.count(AgentRun.id)).where(AgentRun.tenant_id == tid, AgentRun.status.in_(["failed", "dead_letter"]))) or 0
    pending_approvals = await db.scalar(select(func.count(Approval.id)).where(Approval.tenant_id == tid, Approval.status == "pending")) or 0
    open_tasks = await db.scalar(select(func.count(Task.id)).where(Task.tenant_id == tid, Task.status.in_(["pending", "queued", "running", "waiting_approval"]))) or 0
    leads_generated = await db.scalar(select(func.count(BusinessLead.id)).where(BusinessLead.tenant_id == tid, BusinessLead.deleted_at.is_(None))) or 0
    proposals_generated = await db.scalar(select(func.count(Proposal.id)).where(Proposal.tenant_id == tid, Proposal.deleted_at.is_(None))) or 0
    quotations_count = await db.scalar(select(func.count(Quotation.id)).where(Quotation.tenant_id == tid, Quotation.deleted_at.is_(None))) or 0
    pipeline_value_inr = await db.scalar(select(func.coalesce(func.sum(Quotation.total_inr), 0.0)).where(Quotation.tenant_id == tid, Quotation.deleted_at.is_(None))) or 0.0
    tickets_count = await db.scalar(select(func.count(SupportTicket.id)).where(SupportTicket.tenant_id == tid, SupportTicket.deleted_at.is_(None))) or 0
    infra_spend_inr = await db.scalar(select(func.coalesce(func.sum(Expense.amount_inr), 0.0)).where(Expense.tenant_id == tid, Expense.billing_month == current_billing_month(), Expense.deleted_at.is_(None))) or 0.0

    employee_count = await db.scalar(select(func.count(User.id)).where(User.tenant_id == tid, User.is_active.is_(True), User.deleted_at.is_(None))) or 0
    occupied_seats = await db.scalar(select(func.count(func.distinct(UserRole.role_id))).where(UserRole.tenant_id == tid)) or 0

    budget = await get_budget_status(db, tid)
    return {
        "workforce": {
            "total_registered_agents": int(total_agents),
            "active_agents": int(active_agents),
            "idle_agents": int(idle_agents),
            "target_employee_headcount": 10,
            "actual_employee_count": int(employee_count),
            "total_supervisory_seats": 10,
            "occupied_seat_count": int(occupied_seats),
        },
        "operations": {
            "failed_executions": int(failed_runs),
            "pending_approvals": int(pending_approvals),
            "open_tasks": int(open_tasks),
            "customer_tickets": int(tickets_count),
        },
        "revenue": {
            "leads_generated": int(leads_generated),
            "proposals_generated": int(proposals_generated),
            "quotations_generated": int(quotations_count),
            "revenue_pipeline_inr": round(float(pipeline_value_inr), 2),
        },
        "budget": {
            "billing_month": budget.billing_month,
            "monthly_ai_spending_inr": budget.committed_inr,
            "infrastructure_spending_inr": round(float(infra_spend_inr), 2),
            "hard_limit_inr": budget.hard_limit_inr,
            "budget_remaining_inr": budget.remaining_inr,
            "tier": budget.tier,
            "emergency_stop_active": budget.emergency_stop_active,
        },
        "system_health": "halted" if budget.emergency_stop_active else "healthy",
    }


@router.get("/budget/status")
async def get_budget_endpoint(
    principal: AuthenticatedPrincipal = Depends(require_permission("budget:read")),
    db: AsyncSession = Depends(get_db),
):
    snap = await get_budget_status(db, principal.tenant_id)
    return snap.__dict__


@router.get("/budget/ledger")
async def get_cost_ledger(
    principal: AuthenticatedPrincipal = Depends(require_permission("budget:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.scalars(
            select(CostLedger)
            .where(CostLedger.tenant_id == principal.tenant_id)
            .order_by(CostLedger.created_at.desc())
            .limit(100)
        )
    ).all()
    return {
        "entries": [
            {
                "reservation_id": r.reservation_id,
                "billing_month": r.billing_month,
                "category": r.category,
                "reserved_inr": r.reserved_inr,
                "settled_inr": r.settled_inr,
                "status": r.status,
                "notes": r.notes,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }


@router.post("/budget/override")
async def toggle_founder_budget_override(
    body: BudgetOverrideRequest,
    principal: AuthenticatedPrincipal = Depends(require_seats(["H01"])),
    db: AsyncSession = Depends(get_db),
):
    """Founder (H01) override for ₹42,500 threshold (still strictly capped at ₹50,000 hard limit)."""
    policy = await _get_or_create_policy(db, principal.tenant_id, current_billing_month(), lock=True)
    policy.founder_override_active = body.enabled
    db.add(
        AuditLog(
            tenant_id=principal.tenant_id,
            actor_type="user",
            actor_id=principal.user_id,
            action="founder_budget_override",
            resource_type="budget_policy",
            resource_id=policy.id,
            metadata_json={"enabled": body.enabled, "reason": body.reason},
        )
    )
    await db.commit()
    return {"founder_override_active": policy.founder_override_active, "hard_limit_inr": policy.hard_limit_inr}


@router.post("/system/emergency-stop")
async def toggle_global_emergency_stop(
    body: EmergencyStopRequest,
    principal: AuthenticatedPrincipal = Depends(require_seats(["H01"])),
    db: AsyncSession = Depends(get_db),
):
    setting = await db.scalar(
        select(SystemSetting).where(
            SystemSetting.tenant_id == principal.tenant_id, SystemSetting.key == "global_kill_switch"
        )
    )
    if setting:
        setting.value_json = {"enabled": body.enabled, "reason": body.reason}
        setting.updated_by = principal.user_id
    else:
        db.add(
            SystemSetting(
                tenant_id=principal.tenant_id,
                key="global_kill_switch",
                value_json={"enabled": body.enabled, "reason": body.reason},
                updated_by=principal.user_id,
            )
        )
    policy = await _get_or_create_policy(db, principal.tenant_id, current_billing_month(), lock=True)
    policy.emergency_stop_active = body.enabled
    db.add(
        AuditLog(
            tenant_id=principal.tenant_id,
            actor_type="user",
            actor_id=principal.user_id,
            action="global_emergency_stop",
            resource_type="system_setting",
            resource_id="global_kill_switch",
            metadata_json={"enabled": body.enabled, "reason": body.reason},
        )
    )
    await db.commit()
    return {"global_emergency_stop": body.enabled, "reason": body.reason}


@router.get("/models/providers")
async def list_model_providers(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    providers = (await db.scalars(select(ModelProvider).order_by(ModelProvider.code))).all()
    return {
        "providers": [
            {
                "code": p.code,
                "display_name": p.display_name,
                "is_enabled": p.is_enabled,
                "has_valid_credentials": p.has_valid_credentials,
                "rate_limit_rpm": p.rate_limit_rpm,
            }
            for p in providers
        ]
    }


@router.get("/models/usage")
async def list_model_usage(
    principal: AuthenticatedPrincipal = Depends(require_permission("budget:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.scalars(
            select(ModelUsage)
            .where(ModelUsage.tenant_id == principal.tenant_id)
            .order_by(ModelUsage.created_at.desc())
            .limit(100)
        )
    ).all()
    return {
        "usage": [
            {
                "provider_code": r.provider_code,
                "model_name": r.model_name,
                "prompt_tokens": r.prompt_tokens,
                "completion_tokens": r.completion_tokens,
                "actual_cost_inr": r.actual_cost_inr,
                "latency_ms": r.latency_ms,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }


@router.get("/integrations")
async def list_integrations(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.scalars(
            select(Integration)
            .where(Integration.tenant_id == principal.tenant_id)
            .order_by(Integration.code)
        )
    ).all()
    return {
        "integrations": [
            {
                "code": i.code,
                "name": i.name,
                "is_enabled": i.is_enabled,
                "health_status": i.health_status,
                "last_error": i.last_error,
                "last_checked_at": i.last_checked_at.isoformat() if i.last_checked_at else None,
            }
            for i in rows
        ]
    }


@router.post("/integrations/{code}/health")
async def probe_integration_health(
    code: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("integrations:manage")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await check_integration_health(db, principal.tenant_id, code)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/audit/logs")
async def list_audit_logs(
    principal: AuthenticatedPrincipal = Depends(require_permission("audit:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.scalars(
            select(AuditLog)
            .where(AuditLog.tenant_id == principal.tenant_id)
            .order_by(AuditLog.created_at.desc())
            .limit(100)
        )
    ).all()
    return {
        "logs": [
            {
                "id": r.id,
                "actor_type": r.actor_type,
                "actor_id": r.actor_id,
                "action": r.action,
                "resource_type": r.resource_type,
                "resource_id": r.resource_id,
                "metadata": r.metadata_json,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }


@router.get("/incidents")
async def list_incidents(
    principal: AuthenticatedPrincipal = Depends(require_permission("audit:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.scalars(
            select(Incident)
            .where(Incident.tenant_id == principal.tenant_id)
            .order_by(Incident.created_at.desc())
            .limit(100)
        )
    ).all()
    return {
        "incidents": [
            {
                "id": r.id,
                "severity": r.severity,
                "category": r.category,
                "title": r.title,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }
