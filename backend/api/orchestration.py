"""AI CEO Orchestrator, Task Center, Workflows (WF01-WF15), and Sales-to-Quotation APIs."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.schemas import CeoObjectiveRequest, SalesToQuotationRequest
from backend.core.database import get_db
from backend.models.orchestration import Task, WorkflowDefinition
from backend.orchestration.ai_ceo import orchestrate_objective
from backend.orchestration.paperclip_service import can_principal_view_task
from backend.orchestration.queue_engine import recover_interrupted_runs
from backend.orchestration.scheduler import (
    emit_business_event,
    evaluate_due_schedules,
    get_system_health_snapshot,
)
from backend.security.rbac import AuthenticatedPrincipal, require_permission
from backend.workflows.sales_to_quotation import (
    resume_sales_outreach_after_approval,
    run_sales_to_quotation_pipeline,
)

router = APIRouter(prefix="/api/v1", tags=["AI CEO, Tasks & Workflows"])


@router.post("/ceo/objectives")
async def submit_ceo_objective(
    body: CeoObjectiveRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await orchestrate_objective(
            db=db,
            tenant_id=principal.tenant_id,
            objective=body.objective,
            requested_by_user_id=principal.user_id,
            idempotency_key=body.idempotency_key,
            execute_now=body.execute_now,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/tasks")
async def list_tasks(
    status_filter: str | None = None,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:read")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Task).where(Task.tenant_id == principal.tenant_id, Task.deleted_at.is_(None))
    if status_filter:
        stmt = stmt.where(Task.status == status_filter)
    tasks = [
        t
        for t in (await db.scalars(stmt.order_by(Task.created_at.desc()).limit(100))).all()
        if can_principal_view_task(t, principal.is_founder, principal.seats, principal.user_id)
    ]
    return {
        "total": len(tasks),
        "tasks": [
            {
                "id": t.id,
                "title": t.title,
                "category": t.category,
                "status": t.status,
                "priority": t.priority,
                "parent_task_id": t.parent_task_id,
                "checkout_run_id": t.checkout_run_id,
                "checkout_worker_id": t.checkout_worker_id,
                "is_private": t.is_private,
                "created_at": t.created_at.isoformat(),
            }
            for t in tasks
        ],
    }


@router.post("/tasks/{task_id}/cancel")
async def cancel_task(
    task_id: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    task = await db.get(Task, task_id)
    if not task or task.tenant_id != principal.tenant_id:
        raise HTTPException(status_code=404, detail="Task not found")
    task.status = "cancelled"
    await db.commit()
    return {"id": task.id, "status": task.status}


@router.post("/tasks/recover")
async def recover_tasks(
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:manage")),
    db: AsyncSession = Depends(get_db),
):
    count = await recover_interrupted_runs(db, principal.tenant_id)
    await db.commit()
    return {"recovered_runs": count}


@router.get("/workflows")
async def list_workflows(
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:read")),
    db: AsyncSession = Depends(get_db),
):
    wfs = (
        await db.scalars(
            select(WorkflowDefinition)
            .where(WorkflowDefinition.tenant_id == principal.tenant_id)
            .order_by(WorkflowDefinition.code)
        )
    ).all()
    return {
        "total": len(wfs),
        "workflows": [
            {
                "id": w.id,
                "code": w.code,
                "name": w.name,
                "department_code": w.department_code,
                "engine_type": w.engine_type,
                "is_active": w.is_active,
            }
            for w in wfs
        ],
    }


@router.post("/workflows/sales-to-quotation")
async def trigger_sales_to_quotation(
    body: SalesToQuotationRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    return await run_sales_to_quotation_pipeline(
        db=db,
        tenant_id=principal.tenant_id,
        company_name=body.company_name,
        industry=body.industry,
        country=body.country,
        contact_name=body.contact_name,
        contact_email=body.contact_email,
        service_code=body.service_code,
        estimated_hours=body.estimated_hours,
        monthly_retainer_inr=body.monthly_retainer_inr,
        discount_pct=body.discount_pct,
        requested_by_user_id=principal.user_id,
        region_code=body.region_code,
        currency=body.currency,
        tax_id_ref=body.tax_id_ref,
    )


@router.post("/workflows/sales-to-quotation/{quotation_id}/execute-approved")
async def execute_approved_quotation_outreach(
    quotation_id: str,
    approval_id: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("approvals:decide")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await resume_sales_outreach_after_approval(
            db=db,
            tenant_id=principal.tenant_id,
            quotation_id=quotation_id,
            approval_id=approval_id,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/scheduler/tick")
async def trigger_scheduler_tick(
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:manage")),
    db: AsyncSession = Depends(get_db),
):
    return await evaluate_due_schedules(db, principal.tenant_id)


@router.post("/events/emit")
async def emit_event_endpoint(
    event_name: str,
    payload: dict[str, Any] | None = None,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await emit_business_event(db, principal.tenant_id, event_name, payload or {})
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/system/health")
async def system_health_endpoint(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    return await get_system_health_snapshot(db, principal.tenant_id)
