"""Bounded-concurrency task queue, loop/spawn guards, retry/backoff, DLQ, and restart recovery."""

import asyncio
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.config import get_settings
from backend.models.governance import AuditLog, Incident
from backend.models.identity import SystemSetting
from backend.models.orchestration import AgentRun, Task
from backend.models.workforce import Agent

MAX_DELEGATION_DEPTH = 5


def assert_no_runaway_loop(depth: int, requested_agent_code: str, existing_codes: set[str]) -> None:
    """Prevent infinite orchestration loops and unauthorized agent spawning."""
    if depth > MAX_DELEGATION_DEPTH:
        raise RuntimeError(f"Execution depth {depth} exceeded safe ceiling ({MAX_DELEGATION_DEPTH}).")
    if requested_agent_code not in existing_codes:
        raise PermissionError(
            f"Unauthorized agent spawn blocked: '{requested_agent_code}' is not in the 100-agent registry."
        )


async def run_bounded_batch(
    tasks: list[Callable[[], Awaitable[Any]]],
    concurrency: int = 5,
) -> list[Any]:
    """Execute coroutines under strict bounded concurrency (default 5)."""
    sem = asyncio.Semaphore(max(1, min(concurrency, 25)))

    async def _guarded(fn: Callable[[], Awaitable[Any]]) -> Any:
        async with sem:
            return await fn()

    return await asyncio.gather(*(_guarded(t) for t in tasks))


async def get_worker_concurrency(db: AsyncSession, tenant_id: str) -> int:
    setting = await db.scalar(
        select(SystemSetting).where(
            SystemSetting.tenant_id == tenant_id,
            SystemSetting.key == "worker_concurrency",
        )
    )
    if setting and isinstance(setting.value_json, dict):
        val = int(setting.value_json.get("max_concurrent_tasks", 5))
        return max(1, min(val, 25))
    return max(1, min(get_settings().worker_concurrency, 25))


async def recover_interrupted_runs(db: AsyncSession, tenant_id: str) -> int:
    """Re-queue any 'running' runs left over from an unexpected process restart."""
    stale_runs = (
        await db.scalars(
            select(AgentRun).where(
                AgentRun.tenant_id == tenant_id,
                AgentRun.status == "running",
            )
        )
    ).all()
    recovered = 0
    for run in stale_runs:
        run.status = "queued"
        run.error_message = "Recovered after worker/application restart"
        task = await db.get(Task, run.task_id)
        if task and task.status == "running":
            task.status = "queued"
        recovered += 1
    if recovered:
        db.add(
            AuditLog(
                tenant_id=tenant_id,
                actor_type="system",
                actor_id="queue_recovery",
                action="runs_recovered_after_restart",
                resource_type="agent_run",
                resource_id="batch",
                metadata_json={"recovered_count": recovered},
            )
        )
        await db.flush()
    return recovered


async def execute_run_with_retry(
    db: AsyncSession,
    run: AgentRun,
    agent: Agent,
    task: Task,
    handler: Callable[[], Awaitable[dict]],
) -> AgentRun:
    """Execute an AgentRun with timeout, retry policy, and dead-letter queue handling."""
    retry_cfg = agent.retry_policy_json or {"max_retries": 3, "backoff_seconds": 1}
    max_retries = int(retry_cfg.get("max_retries", 3))
    backoff_base = float(retry_cfg.get("backoff_seconds", 1))
    timeout_s = max(5, int(agent.timeout_seconds or 120))

    run.status = "running"
    run.started_at = datetime.now(timezone.utc)
    task.status = "running"
    await db.flush()

    while run.attempt_number <= max_retries:
        try:
            result = await asyncio.wait_for(handler(), timeout=timeout_s)
            run.finished_at = datetime.now(timezone.utc)
            if run.started_at:
                run.duration_ms = int(
                    (run.finished_at - run.started_at).total_seconds() * 1000
                )
            run.output_payload_json = result
            if result.get("status") == "waiting_approval":
                run.status = "waiting_approval"
                task.status = "waiting_approval"
            else:
                run.status = "completed"
                task.status = "completed"
                task.result_json = result
            run.checkpoint_state_json = {
                "last_attempt": run.attempt_number,
                "status": run.status,
                "saved_at": run.finished_at.isoformat(),
            }
            await db.flush()
            return run
        except Exception as exc:
            run.error_message = str(exc)
            if run.attempt_number >= max_retries:
                run.status = "dead_letter"
                run.dead_lettered = True
                run.finished_at = datetime.now(timezone.utc)
                task.status = "dead_letter"
                db.add(
                    Incident(
                        tenant_id=task.tenant_id,
                        severity="high",
                        category="dead_letter_task",
                        title=f"Task {task.title[:80]} moved to DLQ after {max_retries} attempts",
                        details_json={
                            "task_id": task.id,
                            "run_id": run.id,
                            "agent_code": agent.agent_code,
                            "error": str(exc),
                        },
                    )
                )
                await db.flush()
                return run
            run.attempt_number += 1
            await asyncio.sleep(min(0.2 * run.attempt_number, backoff_base))
    return run
