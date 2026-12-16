"""Human-in-the-Loop (HITL) Approval Inbox APIs."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.schemas import ApprovalDecisionRequest
from backend.approvals.service import decide_approval
from backend.core.database import get_db
from backend.models.governance import Approval, ApprovalHistory
from backend.models.workforce import Agent
from backend.security.rbac import AuthenticatedPrincipal, require_permission

router = APIRouter(prefix="/api/v1/approvals", tags=["Human Approval Engine"])


@router.get("")
async def list_approvals(
    status_filter: str | None = Query(default=None),
    principal: AuthenticatedPrincipal = Depends(require_permission("approvals:read")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Approval).where(Approval.tenant_id == principal.tenant_id)
    if status_filter:
        stmt = stmt.where(Approval.status == status_filter)
    rows = (await db.scalars(stmt.order_by(Approval.created_at.desc()).limit(100))).all()
    agent_ids = {r.requesting_agent_id for r in rows}
    agent_map = (
        {
            a.id: a.agent_code
            for a in (await db.scalars(select(Agent).where(Agent.id.in_(agent_ids)))).all()
        }
        if agent_ids
        else {}
    )
    return {
        "total": len(rows),
        "approvals": [
            {
                "id": r.id,
                "requesting_agent": agent_map.get(r.requesting_agent_id, r.requesting_agent_id),
                "requested_action": r.requested_action,
                "action_category": r.action_category,
                "business_reason": r.business_reason,
                "supporting_data": r.supporting_data_json,
                "estimated_cost_inr": r.estimated_cost_inr,
                "risk_level": r.risk_level,
                "assigned_seat_code": r.assigned_seat_code,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
                "decided_at": r.decided_at.isoformat() if r.decided_at else None,
            }
            for r in rows
        ],
    }


@router.post("/{approval_id}/decide")
async def decide_approval_endpoint(
    approval_id: str,
    body: ApprovalDecisionRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("approvals:decide")),
    db: AsyncSession = Depends(get_db),
):
    try:
        approval = await decide_approval(
            db=db,
            approval_id=approval_id,
            decider_user_id=principal.user_id,
            decider_seats=principal.seats,
            is_founder=principal.is_founder,
            decision=body.decision,
            comment=body.comment,
        )
        await db.commit()
        return {
            "id": approval.id,
            "status": approval.status,
            "decided_by_user_id": approval.decided_by_user_id,
            "decided_at": approval.decided_at.isoformat() if approval.decided_at else None,
        }
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{approval_id}/history")
async def get_approval_history(
    approval_id: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("approvals:read")),
    db: AsyncSession = Depends(get_db),
):
    hist = (
        await db.scalars(
            select(ApprovalHistory)
            .where(ApprovalHistory.approval_id == approval_id)
            .order_by(ApprovalHistory.decided_at.desc())
        )
    ).all()
    return {
        "history": [
            {
                "id": h.id,
                "actor_user_id": h.actor_user_id,
                "decision": h.decision,
                "comment": h.comment,
                "decided_at": h.decided_at.isoformat(),
            }
            for h in hist
        ]
    }
