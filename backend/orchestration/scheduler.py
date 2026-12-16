"""Mixed-execution Scheduler (croniter), Event Bus, and Redis/DB Task Queue."""

from datetime import datetime, timezone
import json
from typing import Any
import uuid

from croniter import croniter
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.config import get_settings
from backend.models.governance import AuditLog
from backend.models.orchestration import AgentRun, Task, TaskAssignment
from backend.models.workforce import Agent, AgentSchedule, AgentVersion
from backend.orchestration.queue_engine import execute_run_with_retry
from backend.routing.model_router import RoutingRequest, route_and_execute

EVENT_AGENT_MAP: dict[str, list[str]] = {
    "lead_discovered": ["SAL-006", "SAL-007"],
    "meeting_booked": ["SAL-012"],
    "ticket_received": ["SUP-005", "SUP-002"],
    "whatsapp_inbound": ["SUP-003"],
    "email_inbound": ["SUP-004"],
    "customer_won": ["SUP-008", "OPS-002"],
    "pr_opened": ["DEV-011", "DEV-012", "DEV-015"],
    "candidate_applied": ["HR-004"],
    "document_uploaded": ["OPS-004"],
    "cross_dept_blocked": ["MGT-005"],
}


class RedisQueueClient:
    """Optional Redis LPUSH/RPOP queue wrapper with safe fallback when Redis is unconfigured."""

    def __init__(self) -> None:
        self.redis_url = (get_settings().redis_url or "").strip()

    @property
    def is_configured(self) -> bool:
        return bool(self.redis_url)

    async def ping(self) -> dict[str, Any]:
        if not self.is_configured:
            return {"configured": False, "reachable": False, "mode": "db_queue_fallback"}
        try:
            import redis.asyncio as aioredis

            client = aioredis.from_url(self.redis_url, decode_responses=True)
            ok = await client.ping()
            qlen = await client.llen("rks:tasks:queue")
            await client.aclose()
            return {"configured": True, "reachable": bool(ok), "mode": "redis", "queue_depth": qlen}
        except Exception as exc:
            return {"configured": True, "reachable": False, "mode": "db_queue_fallback", "error": type(exc).__name__}

    async def enqueue(self, payload: dict[str, Any]) -> bool:
        if not self.is_configured:
            return False
        try:
            import redis.asyncio as aioredis

            client = aioredis.from_url(self.redis_url, decode_responses=True)
            await client.lpush("rks:tasks:queue", json.dumps(payload))
            await client.aclose()
            return True
        except Exception:
            return False


async def evaluate_due_schedules(
    db: AsyncSession, tenant_id: str, now: datetime | None = None
) -> dict[str, Any]:
    """Evaluate enabled cron schedules (Wave-1 safe) and enqueue due agent tasks idempotently."""
    current = now or datetime.now(timezone.utc)
    schedules = (
        await db.scalars(
            select(AgentSchedule).where(
                AgentSchedule.tenant_id == tenant_id,
                AgentSchedule.is_enabled.is_(True),
            )
        )
    ).all()

    redis_q = RedisQueueClient()
    enqueued: list[str] = []
    for sched in schedules:
        agent = await db.get(Agent, sched.agent_id)
        if not agent or not agent.is_active or agent.is_paused:
            continue

        base = sched.last_run_at or current.replace(hour=0, minute=0, second=0, microsecond=0)
        if base.tzinfo is None:
            base = base.replace(tzinfo=timezone.utc)
        next_dt = croniter(sched.cron_expr, base).get_next(datetime)
        if next_dt <= current or sched.next_run_at is None:
            slot_key = f"sched-{agent.agent_code}-{current.strftime('%Y%m%d%H')}"
            exists = await db.scalar(
                select(Task).where(Task.tenant_id == tenant_id, Task.idempotency_key == slot_key)
            )
            if not exists:
                task = Task(
                    tenant_id=tenant_id,
                    idempotency_key=slot_key,
                    department_id=agent.department_id,
                    title=f"[Scheduled:{agent.agent_code}] {agent.name}",
                    objective=(sched.payload_json or {}).get("objective", f"Scheduled run for {agent.agent_code}"),
                    category="scheduled_job",
                    status="queued",
                    intelligence_level="deterministic" if agent.model_preference == "deterministic" else "standard",
                )
                db.add(task)
                await db.flush()
                db.add(TaskAssignment(tenant_id=tenant_id, task_id=task.id, agent_id=agent.id))
                await redis_q.enqueue({"task_id": task.id, "agent_code": agent.agent_code})
                enqueued.append(agent.agent_code)
            sched.last_run_at = current
            sched.next_run_at = croniter(sched.cron_expr, current).get_next(datetime)

    await db.commit()
    return {"checked_schedules": len(schedules), "enqueued_agents": enqueued}


async def emit_business_event(
    db: AsyncSession,
    tenant_id: str,
    event_name: str,
    payload: dict[str, Any],
    execute_now: bool = True,
) -> dict[str, Any]:
    """Dispatch event-triggered agents mapped to a business event."""
    target_codes = EVENT_AGENT_MAP.get(event_name)
    if not target_codes:
        raise ValueError(f"Unsupported event_name: {event_name}")

    triggered: list[dict[str, Any]] = []
    for code in target_codes:
        agent = await db.scalar(
            select(Agent).where(Agent.tenant_id == tenant_id, Agent.agent_code == code)
        )
        if not agent or not agent.is_active or agent.is_paused:
            continue
        task = Task(
            tenant_id=tenant_id,
            idempotency_key=f"evt-{event_name}-{code}-{uuid.uuid4().hex[:10]}",
            department_id=agent.department_id,
            title=f"[Event:{event_name}] {code}",
            objective=f"Handle business event '{event_name}'",
            category=f"event:{event_name}",
            payload_json=payload,
            status="queued",
            intelligence_level="deterministic" if agent.model_preference == "deterministic" else "standard",
        )
        db.add(task)
        await db.flush()
        db.add(TaskAssignment(tenant_id=tenant_id, task_id=task.id, agent_id=agent.id))

        if execute_now:
            version = await db.scalar(
                select(AgentVersion).where(AgentVersion.agent_id == agent.id, AgentVersion.is_current.is_(True))
            )
            run = AgentRun(
                tenant_id=tenant_id,
                task_id=task.id,
                agent_id=agent.id,
                agent_version_id=version.id if version else None,
                status="queued",
                worker_id="event-bus-worker",
                input_payload_json=payload,
            )
            db.add(run)
            await db.flush()

            async def _run_evt(_agent=agent, _version=version, _run=run, _task=task):
                res = await route_and_execute(
                    db,
                    tenant_id,
                    RoutingRequest(
                        objective=_task.objective,
                        system_instructions=_version.system_instructions if _version else f"You are {_agent.agent_code}",
                        user_payload=json.dumps(payload),
                        intelligence_level=_task.intelligence_level,
                        complexity="low",
                        agent_id=_agent.id,
                        department_id=_agent.department_id,
                        agent_run_id=_run.id,
                    ),
                )
                return {"status": "completed", "agent_code": _agent.agent_code, "summary": res.output_text}

            await execute_run_with_retry(db, run, agent, task, _run_evt)
        triggered.append({"agent_code": code, "task_id": task.id, "status": task.status})

    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_type="system",
            actor_id="event_bus",
            action=f"event_emitted:{event_name}",
            resource_type="event",
            resource_id=event_name,
            metadata_json={"triggered_count": len(triggered)},
        )
    )
    await db.commit()
    return {"event_name": event_name, "triggered": triggered}


async def get_system_health_snapshot(db: AsyncSession, tenant_id: str) -> dict[str, Any]:
    redis_status = await RedisQueueClient().ping()
    queued_tasks = await db.scalar(
        select(func.count(Task.id)).where(Task.tenant_id == tenant_id, Task.status == "queued")
    ) or 0
    running_tasks = await db.scalar(
        select(func.count(Task.id)).where(Task.tenant_id == tenant_id, Task.status == "running")
    ) or 0
    dlq_tasks = await db.scalar(
        select(func.count(Task.id)).where(Task.tenant_id == tenant_id, Task.status == "dead_letter")
    ) or 0
    enabled_schedules = await db.scalar(
        select(func.count(AgentSchedule.id)).where(
            AgentSchedule.tenant_id == tenant_id, AgentSchedule.is_enabled.is_(True)
        )
    ) or 0
    return {
        "database": "connected",
        "queue": redis_status,
        "queue_depth": int(queued_tasks),
        "running_tasks": int(running_tasks),
        "dead_letter_tasks": int(dlq_tasks),
        "enabled_cron_schedules": int(enabled_schedules),
        "worker_concurrency_default": get_settings().worker_concurrency,
    }
