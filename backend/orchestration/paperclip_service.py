"""Paperclip-inspired orchestration services: Atomic Task Checkout, Eval Kernel, Agent Chat, Review & Tool Gateway."""

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.governance import AuditLog
from backend.models.orchestration import Task
from backend.models.paperclip import (
    AgentChatMessage,
    AgentChatThread,
    AgentEvalRun,
    AgentEvalSuite,
    DocumentReviewComment,
    ToolGatewayRule,
)
from backend.models.workforce import Agent, AgentVersion
from backend.orchestration.memory_service import retrieve_mission_context
from backend.orchestration.mission_engine import launch_mission
from backend.routing.model_router import RoutingRequest, route_and_execute
from backend.security.prompt_defense import isolate_untrusted_content

_CHECKOUT_LOCKS: dict[tuple[int, str], asyncio.Lock] = {}


def _get_checkout_lock(tenant_id: str) -> asyncio.Lock:
    loop_id = id(asyncio.get_running_loop())
    key = (loop_id, tenant_id)
    lock = _CHECKOUT_LOCKS.get(key)
    if lock is None:
        lock = asyncio.Lock()
        _CHECKOUT_LOCKS[key] = lock
    return lock


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


# --- Capability #1: Atomic Task Checkout & Wakeup Coalescing ---
async def atomic_checkout_task(
    db: AsyncSession,
    tenant_id: str,
    task_id: str,
    worker_id: str,
    ttl_seconds: int = 120,
) -> dict[str, Any]:
    """Atomically claim a task for exclusive execution; blocks concurrent duplicate claims."""
    lock = _get_checkout_lock(tenant_id)
    async with lock:
        stmt = select(Task).where(Task.tenant_id == tenant_id, Task.id == task_id, Task.deleted_at.is_(None))
        if db.bind and db.bind.dialect.name == "postgresql":
            stmt = stmt.with_for_update()
        task = await db.scalar(stmt)
        if not task:
            raise ValueError("Task not found")
        if task.status in {"completed", "cancelled"}:
            raise RuntimeError(f"Task already finalized ({task.status})")

        now = datetime.now(timezone.utc)
        expires = _as_utc(task.checkout_expires_at)
        if task.checkout_run_id and expires and expires > now and task.checkout_worker_id != worker_id:
            raise FileExistsError(
                f"Task locked by worker '{task.checkout_worker_id}' (run {task.checkout_run_id}) until {expires.isoformat()}"
            )

        run_token = str(uuid.uuid4())
        task.checkout_run_id = run_token
        task.checkout_worker_id = worker_id
        task.checkout_expires_at = now + timedelta(seconds=max(15, min(ttl_seconds, 3600)))
        task.status = "running"
        await db.commit()
        return {
            "task_id": task.id,
            "checkout_run_id": run_token,
            "worker_id": worker_id,
            "expires_at": task.checkout_expires_at.isoformat(),
        }


async def release_task_checkout(
    db: AsyncSession,
    tenant_id: str,
    task_id: str,
    checkout_run_id: str,
    final_status: str = "completed",
) -> Task:
    task = await db.scalar(select(Task).where(Task.tenant_id == tenant_id, Task.id == task_id))
    if not task:
        raise ValueError("Task not found")
    if task.checkout_run_id and task.checkout_run_id != checkout_run_id:
        raise PermissionError("Checkout run lease mismatch; cannot release another worker's lock")
    task.checkout_run_id = None
    task.checkout_worker_id = None
    task.checkout_expires_at = None
    task.status = final_status
    await db.commit()
    return task


async def coalesced_wakeup(
    db: AsyncSession,
    tenant_id: str,
    agent_code: str,
    coalesce_key: str,
    objective: str,
    is_private: bool = False,
    allowed_seat_codes: list[str] | None = None,
) -> dict[str, Any]:
    """Coalesce duplicate wakeup signals for the same active key instead of queuing duplicate work."""
    existing = await db.scalar(
        select(Task).where(
            Task.tenant_id == tenant_id,
            Task.wakeup_coalesce_key == coalesce_key,
            Task.status.in_(["pending", "queued", "running", "waiting_approval"]),
            Task.deleted_at.is_(None),
        )
    )
    if existing:
        return {"coalesced": True, "task_id": existing.id, "status": existing.status, "coalesce_key": coalesce_key}

    agent = await db.scalar(select(Agent).where(Agent.tenant_id == tenant_id, Agent.agent_code == agent_code.upper()))
    task = Task(
        tenant_id=tenant_id,
        idempotency_key=f"wake-{coalesce_key}-{uuid.uuid4().hex[:8]}",
        department_id=agent.department_id if agent else None,
        title=f"[Wakeup:{agent_code.upper()}] {objective[:120]}",
        objective=objective,
        category="coalesced_wakeup",
        status="queued",
        wakeup_coalesce_key=coalesce_key,
        is_private=is_private,
        allowed_seat_codes_json=allowed_seat_codes or [],
    )
    db.add(task)
    await db.commit()
    return {"coalesced": False, "task_id": task.id, "status": task.status, "coalesce_key": coalesce_key}


# --- Capability #2: Agent & Skill Eval Kernel ---
async def run_agent_eval_suite(
    db: AsyncSession,
    tenant_id: str,
    suite_id: str,
    candidate_instructions: str | None = None,
) -> AgentEvalRun:
    suite = await db.scalar(
        select(AgentEvalSuite).where(AgentEvalSuite.tenant_id == tenant_id, AgentEvalSuite.id == suite_id)
    )
    if not suite:
        raise ValueError("Eval suite not found")
    agent = await db.scalar(select(Agent).where(Agent.tenant_id == tenant_id, Agent.agent_code == suite.agent_code))
    if not agent:
        raise ValueError(f"Agent '{suite.agent_code}' not found")
    version = await db.scalar(
        select(AgentVersion).where(AgentVersion.agent_id == agent.id, AgentVersion.is_current.is_(True))
    )
    instructions = candidate_instructions if candidate_instructions is not None else (version.system_instructions if version else "")

    cases = suite.test_cases_json or []
    details: list[dict[str, Any]] = []
    passed_count = 0
    for idx, case in enumerate(cases, start=1):
        res = await route_and_execute(
            db,
            tenant_id,
            RoutingRequest(
                objective=f"EVAL[{suite.code}#{idx}] {case.get('input', '')[:120]}",
                system_instructions=instructions,
                user_payload=str(case.get("input", "")),
                intelligence_level="deterministic",
                complexity="low",
                max_cost_inr=float(case.get("max_cost_inr", 0.0)),
                agent_id=agent.id,
                department_id=agent.department_id,
            ),
        )
        combined = f"{instructions} {res.output_text}".lower()
        expected_kw = [str(k).lower() for k in case.get("expected_keywords", [])]
        forbidden = [str(k).lower() for k in case.get("forbidden_patterns", ["AIza", "sk-", "AKIA"])]
        kw_ok = all(k in combined for k in expected_kw)
        safe_ok = not any(f in res.output_text.lower() or f in instructions.lower() for f in forbidden)
        ok = kw_ok and safe_ok and bool(instructions.strip())
        if ok:
            passed_count += 1
        details.append({"case": idx, "passed": ok, "kw_ok": kw_ok, "safe_ok": safe_ok})

    total = len(cases)
    rate = round((passed_count / total) * 100.0, 2) if total else 0.0
    eval_passed = total > 0 and rate >= suite.min_pass_rate_pct

    run = AgentEvalRun(
        tenant_id=tenant_id,
        suite_id=suite.id,
        agent_code=agent.agent_code,
        agent_version=version.version if version else 1,
        passed_count=passed_count,
        total_count=total,
        pass_rate_pct=rate,
        passed=eval_passed,
        details_json=details,
        status="completed",
    )
    db.add(run)
    await db.commit()
    return run


async def promote_agent_version_with_eval(
    db: AsyncSession,
    tenant_id: str,
    agent_code: str,
    new_instructions: str,
    suite_id: str,
    actor_user_id: str,
) -> dict[str, Any]:
    eval_run = await run_agent_eval_suite(db, tenant_id, suite_id, candidate_instructions=new_instructions)
    if not eval_run.passed:
        raise ValueError(
            f"Promotion blocked: Eval pass rate {eval_run.pass_rate_pct}% below threshold."
        )

    agent = await db.scalar(select(Agent).where(Agent.tenant_id == tenant_id, Agent.agent_code == agent_code.upper()))
    if not agent:
        raise ValueError("Agent not found")
    current = await db.scalar(
        select(AgentVersion).where(AgentVersion.agent_id == agent.id, AgentVersion.is_current.is_(True))
    )
    next_ver = (current.version + 1) if current else 1
    if current:
        current.is_current = False

    new_v = AgentVersion(
        agent_id=agent.id,
        version=next_ver,
        job_description=current.job_description if current else agent.name,
        system_instructions=new_instructions,
        input_schema_json=current.input_schema_json if current else {},
        output_schema_json=current.output_schema_json if current else {},
        evaluation_criteria_json=current.evaluation_criteria_json if current else {},
        is_current=True,
        created_by=actor_user_id,
    )
    db.add(new_v)
    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_type="user",
            actor_id=actor_user_id,
            action="agent_version_promoted_after_eval",
            resource_type="agent",
            resource_id=agent.id,
            metadata_json={"agent_code": agent.agent_code, "version": next_ver, "eval_pass_rate": eval_run.pass_rate_pct},
        )
    )
    await db.commit()
    return {"agent_code": agent.agent_code, "new_version": next_ver, "eval_run_id": eval_run.id, "pass_rate_pct": eval_run.pass_rate_pct}


async def rollback_agent_version(
    db: AsyncSession,
    tenant_id: str,
    agent_code: str,
    target_version: int,
    actor_user_id: str,
) -> dict[str, Any]:
    agent = await db.scalar(select(Agent).where(Agent.tenant_id == tenant_id, Agent.agent_code == agent_code.upper()))
    if not agent:
        raise ValueError("Agent not found")
    versions = (await db.scalars(select(AgentVersion).where(AgentVersion.agent_id == agent.id))).all()
    match = next((v for v in versions if v.version == target_version), None)
    if not match:
        raise ValueError(f"Version v{target_version} not found for {agent.agent_code}")
    for v in versions:
        v.is_current = v.version == target_version
    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_type="user",
            actor_id=actor_user_id,
            action="agent_version_rolled_back",
            resource_type="agent",
            resource_id=agent.id,
            metadata_json={"agent_code": agent.agent_code, "restored_version": target_version},
        )
    )
    await db.commit()
    return {"agent_code": agent.agent_code, "restored_version": target_version}


# --- Capability #4: Interactive Agent Chat & Hand-off ---
async def send_agent_chat_message(
    db: AsyncSession,
    tenant_id: str,
    thread_id: str,
    user_id: str,
    message_text: str,
    is_founder: bool = False,
) -> dict[str, Any]:
    thread = await db.scalar(
        select(AgentChatThread).where(AgentChatThread.tenant_id == tenant_id, AgentChatThread.id == thread_id)
    )
    if not thread:
        raise ValueError("Chat thread not found")
    if thread.is_private and thread.owner_user_id != user_id and not is_founder:
        raise PermissionError("Private agent chat restricted to thread owner or Founder")

    agent = await db.scalar(select(Agent).where(Agent.tenant_id == tenant_id, Agent.agent_code == thread.agent_code))
    if not agent:
        raise ValueError("Assigned agent not found")
    version = await db.scalar(
        select(AgentVersion).where(AgentVersion.agent_id == agent.id, AgentVersion.is_current.is_(True))
    )

    user_msg = AgentChatMessage(
        tenant_id=tenant_id, thread_id=thread.id, sender_type="user", sender_id=user_id, body=message_text
    )
    db.add(user_msg)
    await db.flush()

    mem_ctx = await retrieve_mission_context(db, tenant_id, message_text, is_founder=is_founder)
    context_str = "\n".join(f"[{e['layer']}] {e['summary']}" for e in mem_ctx["entries"])
    res = await route_and_execute(
        db,
        tenant_id,
        RoutingRequest(
            objective=f"Chat with {agent.agent_code}: {message_text[:120]}",
            system_instructions=version.system_instructions if version else agent.name,
            user_payload=f"Context:\n{context_str}\n\nUser:\n{isolate_untrusted_content(message_text, source='agent_chat')}",
            intelligence_level="deterministic" if agent.model_preference == "deterministic" else "standard",
            complexity="low",
            agent_id=agent.id,
            department_id=agent.department_id,
        ),
    )
    reply_body = (
        f"[{agent.agent_code} — {agent.name}] {res.output_text} "
        f"(Memory context entries={len(mem_ctx['entries'])}; ready to hand off to Mission/Task on command.)"
    )
    agent_msg = AgentChatMessage(
        tenant_id=tenant_id, thread_id=thread.id, sender_type="agent", sender_id=agent.agent_code, body=reply_body
    )
    db.add(agent_msg)
    await db.commit()
    return {"thread_id": thread.id, "reply": reply_body, "provider": res.provider_code}


async def handoff_chat_to_mission(
    db: AsyncSession,
    tenant_id: str,
    thread_id: str,
    owner_seat_code: str = "H01",
    budget_inr: float = 30.0,
) -> dict[str, Any]:
    thread = await db.scalar(
        select(AgentChatThread).where(AgentChatThread.tenant_id == tenant_id, AgentChatThread.id == thread_id)
    )
    if not thread:
        raise ValueError("Chat thread not found")
    msgs = (
        await db.scalars(
            select(AgentChatMessage)
            .where(AgentChatMessage.thread_id == thread.id, AgentChatMessage.sender_type == "user")
            .order_by(AgentChatMessage.created_at.desc())
            .limit(3)
        )
    ).all()
    summary = " | ".join(reversed([m.body for m in msgs])) or thread.title
    msn = await launch_mission(
        db=db,
        tenant_id=tenant_id,
        objective=f"[Chat Handoff {thread.agent_code}] {summary}",
        owner_seat_code=owner_seat_code,
        budget_inr=budget_inr,
    )
    thread.linked_mission_id = msn["id"]
    db.add(
        AgentChatMessage(
            tenant_id=tenant_id,
            thread_id=thread.id,
            sender_type="system",
            sender_id="MGT-001",
            body=f"Handed off to Mission {msn['mission_code']} (status={msn['status']}).",
        )
    )
    await db.commit()
    return {"thread_id": thread.id, "mission_id": msn["id"], "mission_code": msn["mission_code"], "status": msn["status"]}


# --- Capability #5: Granular Tool Gateway & Private Task Visibility ---
async def evaluate_tool_gateway(
    db: AsyncSession,
    tenant_id: str,
    agent_code: str,
    tool_name: str,
) -> str:
    """Resolve granular tool policy: agent-specific override -> wildcard '*' rule -> 'allowed'."""
    specific = await db.scalar(
        select(ToolGatewayRule).where(
            ToolGatewayRule.tenant_id == tenant_id,
            ToolGatewayRule.agent_code == agent_code.upper(),
            ToolGatewayRule.tool_name == tool_name,
        )
    )
    if specific:
        return specific.policy
    wildcard = await db.scalar(
        select(ToolGatewayRule).where(
            ToolGatewayRule.tenant_id == tenant_id,
            ToolGatewayRule.agent_code == "*",
            ToolGatewayRule.tool_name == tool_name,
        )
    )
    return wildcard.policy if wildcard else "allowed"


def can_principal_view_task(task: Task, is_founder: bool, seats: list[str], user_id: str) -> bool:
    if not getattr(task, "is_private", False):
        return True
    if is_founder or task.requested_by_user_id == user_id:
        return True
    allowed_seats = set(getattr(task, "allowed_seat_codes_json", []) or [])
    return bool(allowed_seats.intersection(set(seats)))
