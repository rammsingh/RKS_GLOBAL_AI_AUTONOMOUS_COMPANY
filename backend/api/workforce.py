"""Departments (10) & Agent Registry (100 agents) APIs."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.config import get_settings
from backend.core.database import get_db
from backend.models.governance import AuditLog
from backend.models.identity import Department
from backend.models.orchestration import AgentRun
from backend.models.workforce import Agent, AgentTool, AgentVersion
from backend.security.rbac import AuthenticatedPrincipal, require_permission

router = APIRouter(prefix="/api/v1", tags=["Departments & 100-Agent Registry"])


@router.get("/departments")
async def list_departments(
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:read")),
    db: AsyncSession = Depends(get_db),
):
    depts = (
        await db.scalars(
            select(Department)
            .where(Department.tenant_id == principal.tenant_id)
            .order_by(Department.code)
        )
    ).all()
    counts = dict(
        (
            await db.execute(
                select(Agent.department_code, func.count(Agent.id))
                .where(Agent.tenant_id == principal.tenant_id)
                .group_by(Agent.department_code)
            )
        ).all()
    )
    return {
        "total_departments": len(depts),
        "departments": [
            {
                "id": d.id,
                "code": d.code,
                "name": d.name,
                "description": d.description,
                "supervisor_seat_code": d.supervisor_seat_code,
                "director_agent_code": d.director_agent_code,
                "monthly_budget_inr": d.monthly_budget_inr,
                "is_paused": d.is_paused,
                "agent_count": counts.get(d.code, 0),
            }
            for d in depts
        ],
    }


@router.post("/departments/{code}/pause")
async def toggle_department_pause(
    code: str,
    paused: bool = True,
    principal: AuthenticatedPrincipal = Depends(require_permission("emergency:stop")),
    db: AsyncSession = Depends(get_db),
):
    dept = await db.scalar(
        select(Department).where(
            Department.tenant_id == principal.tenant_id, Department.code == code.upper()
        )
    )
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")
    dept.is_paused = paused
    db.add(
        AuditLog(
            tenant_id=principal.tenant_id,
            actor_type="user",
            actor_id=principal.user_id,
            action="department_kill_switch",
            resource_type="department",
            resource_id=dept.id,
            metadata_json={"code": dept.code, "is_paused": paused},
        )
    )
    await db.commit()
    return {"code": dept.code, "is_paused": dept.is_paused}


@router.get("/agents")
async def list_agents(
    department_code: str | None = Query(default=None),
    execution_type: str | None = Query(default=None),
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:read")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Agent).where(Agent.tenant_id == principal.tenant_id)
    if department_code:
        stmt = stmt.where(Agent.department_code == department_code.upper())
    if execution_type:
        stmt = stmt.where(Agent.execution_type == execution_type)
    agents = (await db.scalars(stmt.order_by(Agent.agent_code))).all()
    settings = get_settings()
    return {
        "total": len(agents),
        "poc_allowlist_enabled": settings.poc_allowlist_enabled,
        "agents": [
            {
                "id": a.id,
                "agent_code": a.agent_code,
                "name": a.name,
                "department_code": a.department_code,
                "manager_agent_code": a.manager_agent_code,
                "supervisor_seat_code": a.supervisor_seat_code,
                "execution_type": a.execution_type,
                "permission_level": a.permission_level,
                "model_preference": a.model_preference,
                "monthly_budget_inr": a.monthly_budget_inr,
                "timeout_seconds": a.timeout_seconds,
                "is_active": a.is_active,
                "is_paused": a.is_paused,
                "status": a.status,
            }
            for a in agents
        ],
    }


@router.get("/agents/{agent_code}")
async def get_agent_profile(
    agent_code: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:read")),
    db: AsyncSession = Depends(get_db),
):
    agent = await db.scalar(
        select(Agent).where(
            Agent.tenant_id == principal.tenant_id, Agent.agent_code == agent_code.upper()
        )
    )
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    version = await db.scalar(
        select(AgentVersion).where(AgentVersion.agent_id == agent.id, AgentVersion.is_current.is_(True))
    )
    tools = (await db.scalars(select(AgentTool).where(AgentTool.agent_id == agent.id))).all()
    recent_runs = (
        await db.scalars(
            select(AgentRun)
            .where(AgentRun.agent_id == agent.id)
            .order_by(AgentRun.created_at.desc())
            .limit(10)
        )
    ).all()
    return {
        "id": agent.id,
        "agent_code": agent.agent_code,
        "name": agent.name,
        "department_code": agent.department_code,
        "manager_agent_code": agent.manager_agent_code,
        "supervisor_seat_code": agent.supervisor_seat_code,
        "execution_type": agent.execution_type,
        "permission_level": agent.permission_level,
        "model_preference": agent.model_preference,
        "monthly_budget_inr": agent.monthly_budget_inr,
        "timeout_seconds": agent.timeout_seconds,
        "retry_policy": agent.retry_policy_json,
        "is_active": agent.is_active,
        "is_paused": agent.is_paused,
        "status": agent.status,
        "version": {
            "version": version.version if version else 1,
            "job_description": version.job_description if version else "",
            "system_instructions": version.system_instructions if version else "",
            "input_schema": version.input_schema_json if version else {},
            "output_schema": version.output_schema_json if version else {},
            "evaluation_criteria": version.evaluation_criteria_json if version else {},
        },
        "tools": [
            {
                "tool_name": t.tool_name,
                "category": t.tool_category,
                "risk_tier": t.risk_tier,
                "requires_approval": t.requires_approval,
                "is_enabled": t.is_enabled,
            }
            for t in tools
        ],
        "recent_runs": [
            {
                "id": r.id,
                "status": r.status,
                "duration_ms": r.duration_ms,
                "created_at": r.created_at.isoformat(),
            }
            for r in recent_runs
        ],
    }


@router.post("/agents/{agent_code}/pause")
async def toggle_agent_pause(
    agent_code: str,
    paused: bool = True,
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:manage")),
    db: AsyncSession = Depends(get_db),
):
    agent = await db.scalar(
        select(Agent).where(
            Agent.tenant_id == principal.tenant_id, Agent.agent_code == agent_code.upper()
        )
    )
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    settings = get_settings()
    if settings.poc_allowlist_enabled and not paused and agent.agent_code not in settings.poc_allowed_agent_set:
        raise HTTPException(
            status_code=403,
            detail=f"Agent {agent.agent_code} is outside active POC_ALLOWED_AGENTS allowlist.",
        )
    agent.is_paused = paused
    agent.status = "paused" if paused else "idle"
    await db.commit()
    return {"agent_code": agent.agent_code, "is_paused": agent.is_paused, "status": agent.status}
