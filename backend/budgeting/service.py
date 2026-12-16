"""Backend-enforced INR 50,000 hard budget controller with atomic reservations."""

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.governance import AuditLog, BudgetPolicy, CostLedger, Incident, Notification
from backend.models.identity import Department, SystemSetting
from backend.models.workforce import Agent

_RESERVATION_LOCKS: dict[tuple[int, str], asyncio.Lock] = {}


def _get_tenant_lock(tenant_id: str) -> asyncio.Lock:
    loop_id = id(asyncio.get_running_loop())
    key = (loop_id, tenant_id)
    lock = _RESERVATION_LOCKS.get(key)
    if lock is None:
        lock = asyncio.Lock()
        _RESERVATION_LOCKS[key] = lock
    return lock


class BudgetExceededError(RuntimeError):
    """Raised when a budget cap, threshold gate, or emergency stop blocks execution."""


@dataclass
class BudgetStatusSnapshot:
    billing_month: str
    spent_inr: float
    reserved_inr: float
    committed_inr: float
    daily_committed_inr: float
    hard_limit_inr: float
    remaining_inr: float
    tier: str  # normal, warning_25k, review_35k, founder_approval_42_5k, hard_stop_50k, emergency_stop
    founder_override_active: bool
    emergency_stop_active: bool


def current_billing_month() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


async def _get_or_create_policy(
    db: AsyncSession, tenant_id: str, billing_month: str, lock: bool = False
) -> BudgetPolicy:
    stmt = select(BudgetPolicy).where(
        BudgetPolicy.tenant_id == tenant_id,
        BudgetPolicy.billing_month == billing_month,
    )
    if lock and db.bind and db.bind.dialect.name == "postgresql":
        stmt = stmt.with_for_update()
    policy = await db.scalar(stmt)
    if not policy:
        policy = BudgetPolicy(tenant_id=tenant_id, billing_month=billing_month)
        db.add(policy)
        await db.flush()
    return policy


async def get_budget_status(
    db: AsyncSession, tenant_id: str, billing_month: str | None = None
) -> BudgetStatusSnapshot:
    month = billing_month or current_billing_month()
    policy = await _get_or_create_policy(db, tenant_id, month, lock=False)

    kill_setting = await db.scalar(
        select(SystemSetting).where(
            SystemSetting.tenant_id == tenant_id, SystemSetting.key == "global_kill_switch"
        )
    )
    global_kill = bool((kill_setting.value_json or {}).get("enabled", False)) if kill_setting else False
    emergency = policy.emergency_stop_active or global_kill

    settled_sum = (
        await db.scalar(
            select(func.coalesce(func.sum(CostLedger.settled_inr), 0.0)).where(
                CostLedger.tenant_id == tenant_id,
                CostLedger.billing_month == month,
                CostLedger.status == "settled",
            )
        )
        or 0.0
    )
    reserved_sum = (
        await db.scalar(
            select(func.coalesce(func.sum(CostLedger.reserved_inr), 0.0)).where(
                CostLedger.tenant_id == tenant_id,
                CostLedger.billing_month == month,
                CostLedger.status == "reserved",
            )
        )
        or 0.0
    )

    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    daily_sum = (
        await db.scalar(
            select(
                func.coalesce(
                    func.sum(CostLedger.settled_inr + CostLedger.reserved_inr), 0.0
                )
            ).where(
                CostLedger.tenant_id == tenant_id,
                CostLedger.created_at >= today_start,
                CostLedger.status.in_(["reserved", "settled"]),
            )
        )
        or 0.0
    )

    committed = float(settled_sum) + float(reserved_sum)
    remaining = max(0.0, float(policy.hard_limit_inr) - committed)

    if emergency:
        tier = "emergency_stop"
    elif committed >= policy.hard_limit_inr:
        tier = "hard_stop_50k"
    elif committed >= policy.founder_approval_inr:
        tier = "founder_approval_42_5k"
    elif committed >= policy.review_inr:
        tier = "review_35k"
    elif committed >= policy.warning_inr:
        tier = "warning_25k"
    else:
        tier = "normal"

    return BudgetStatusSnapshot(
        billing_month=month,
        spent_inr=round(float(settled_sum), 4),
        reserved_inr=round(float(reserved_sum), 4),
        committed_inr=round(committed, 4),
        daily_committed_inr=round(float(daily_sum), 4),
        hard_limit_inr=float(policy.hard_limit_inr),
        remaining_inr=round(remaining, 4),
        tier=tier,
        founder_override_active=policy.founder_override_active,
        emergency_stop_active=emergency,
    )


async def reserve_budget(
    db: AsyncSession,
    tenant_id: str,
    estimated_inr: float,
    agent_id: str | None = None,
    department_id: str | None = None,
    category: str = "ai_api",
    is_critical: bool = False,
    notes: str = "",
) -> str:
    """Atomically reserve INR budget before paid LLM execution; blocks concurrent overrun."""
    async with _get_tenant_lock(tenant_id):
        return await _reserve_budget_locked(
            db=db,
            tenant_id=tenant_id,
            estimated_inr=estimated_inr,
            agent_id=agent_id,
            department_id=department_id,
            category=category,
            is_critical=is_critical,
            notes=notes,
        )


async def _reserve_budget_locked(
    db: AsyncSession,
    tenant_id: str,
    estimated_inr: float,
    agent_id: str | None = None,
    department_id: str | None = None,
    category: str = "ai_api",
    is_critical: bool = False,
    notes: str = "",
) -> str:
    month = current_billing_month()
    policy = await _get_or_create_policy(db, tenant_id, month, lock=True)
    snapshot = await get_budget_status(db, tenant_id, month)

    if snapshot.emergency_stop_active:
        raise BudgetExceededError("Emergency stop is active; paid AI executions are halted.")

    if estimated_inr <= 0:
        reservation_id = f"free-{uuid.uuid4().hex[:16]}"
        db.add(
            CostLedger(
                tenant_id=tenant_id,
                billing_month=month,
                category=category,
                department_id=department_id,
                agent_id=agent_id,
                reservation_id=reservation_id,
                reserved_inr=0.0,
                settled_inr=0.0,
                status="reserved",
                notes=notes or "zero-cost deterministic/local reservation",
            )
        )
        await db.flush()
        return reservation_id

    projected_month = snapshot.committed_inr + estimated_inr
    projected_daily = snapshot.daily_committed_inr + estimated_inr

    # 1. Absolute hard monthly ceiling INR 50,000 (never bypassed by any flag)
    if projected_month > policy.hard_limit_inr:
        raise BudgetExceededError(
            f"Hard monthly ceiling ₹{policy.hard_limit_inr:,.2f} reached "
            f"(committed ₹{snapshot.committed_inr:,.2f}, requested ₹{estimated_inr:,.2f})."
        )

    # 1b. AI API monthly sub-ceiling (INR 20,000 allocation inside INR 50,000 ceiling)
    if category == "ai_api":
        ai_spent = (
            await db.scalar(
                select(
                    func.coalesce(
                        func.sum(CostLedger.settled_inr + CostLedger.reserved_inr), 0.0
                    )
                ).where(
                    CostLedger.tenant_id == tenant_id,
                    CostLedger.billing_month == month,
                    CostLedger.category == "ai_api",
                    CostLedger.status.in_(["reserved", "settled"]),
                )
            )
            or 0.0
        )
        if float(ai_spent) + estimated_inr > 20000.0 and not policy.founder_override_active:
            raise BudgetExceededError(
                f"Monthly AI API allocation ₹20,000.00 reached (committed ₹{float(ai_spent):,.2f}); "
                "Founder (H01) override required."
            )

    # 2. INR 42,500 Founder approval gate
    if (
        projected_month > policy.founder_approval_inr
        and not policy.founder_override_active
    ):
        raise BudgetExceededError(
            f"Spending reached ₹{policy.founder_approval_inr:,.2f} threshold; "
            "Founder (H01) approval override required for additional paid AI execution."
        )

    # 3. INR 35,000 Non-essential review gate
    if snapshot.committed_inr >= policy.review_inr and not is_critical and notes == "non_essential":
        raise BudgetExceededError(
            f"Spending exceeded ₹{policy.review_inr:,.2f} review threshold; non-essential execution paused."
        )

    # 4. Daily limit gate
    if projected_daily > policy.daily_limit_inr and not policy.founder_override_active:
        raise BudgetExceededError(
            f"Daily spending limit ₹{policy.daily_limit_inr:,.2f} exceeded "
            f"(today ₹{snapshot.daily_committed_inr:,.2f})."
        )

    # 5. Department & Agent monthly cap checks
    if department_id:
        dept = await db.get(Department, department_id)
        if dept:
            if dept.is_paused:
                raise BudgetExceededError(f"Department {dept.code} is paused by emergency control.")
            dept_spent = (
                await db.scalar(
                    select(func.coalesce(func.sum(CostLedger.settled_inr + CostLedger.reserved_inr), 0.0)).where(
                        CostLedger.tenant_id == tenant_id,
                        CostLedger.billing_month == month,
                        CostLedger.department_id == department_id,
                        CostLedger.status.in_(["reserved", "settled"]),
                    )
                )
                or 0.0
            )
            if float(dept_spent) + estimated_inr > dept.monthly_budget_inr:
                raise BudgetExceededError(
                    f"Department {dept.code} monthly cap ₹{dept.monthly_budget_inr:,.2f} exceeded."
                )

    if agent_id:
        agent = await db.get(Agent, agent_id)
        if agent:
            if agent.is_paused or not agent.is_active:
                raise BudgetExceededError(f"Agent {agent.agent_code} is inactive or paused.")
            agent_spent = (
                await db.scalar(
                    select(func.coalesce(func.sum(CostLedger.settled_inr + CostLedger.reserved_inr), 0.0)).where(
                        CostLedger.tenant_id == tenant_id,
                        CostLedger.billing_month == month,
                        CostLedger.agent_id == agent_id,
                        CostLedger.status.in_(["reserved", "settled"]),
                    )
                )
                or 0.0
            )
            if float(agent_spent) + estimated_inr > agent.monthly_budget_inr:
                raise BudgetExceededError(
                    f"Agent {agent.agent_code} monthly cap ₹{agent.monthly_budget_inr:,.2f} exceeded."
                )

    reservation_id = f"res-{uuid.uuid4().hex[:16]}"
    db.add(
        CostLedger(
            tenant_id=tenant_id,
            billing_month=month,
            category=category,
            department_id=department_id,
            agent_id=agent_id,
            reservation_id=reservation_id,
            reserved_inr=round(estimated_inr, 4),
            settled_inr=0.0,
            status="reserved",
            notes=notes,
        )
    )

    # Emit threshold warning notification at 25k / 35k / 42.5k
    if projected_month >= policy.warning_inr and snapshot.committed_inr < policy.warning_inr:
        db.add(
            Notification(
                tenant_id=tenant_id,
                seat_code="H01",
                title="Budget Warning: INR 25,000 Threshold Reached",
                body=f"Monthly committed spend reached ₹{projected_month:,.2f}.",
            )
        )
        db.add(
            AuditLog(
                tenant_id=tenant_id,
                actor_type="system",
                actor_id="budget_controller",
                action="budget_threshold_warning",
                resource_type="budget_policy",
                resource_id=policy.id,
                metadata_json={"projected_inr": projected_month},
            )
        )

    await db.commit()
    return reservation_id


async def reconcile_budget(
    db: AsyncSession,
    reservation_id: str,
    actual_inr: float,
) -> CostLedger:
    """Settle actual consumption and release unused reserved funds."""
    entry = await db.scalar(
        select(CostLedger).where(CostLedger.reservation_id == reservation_id)
    )
    if not entry:
        raise ValueError(f"Unknown reservation_id: {reservation_id}")

    reserved = float(entry.reserved_inr)
    entry.settled_inr = round(max(0.0, actual_inr), 4)
    entry.reserved_inr = 0.0
    entry.status = "settled"
    entry.settled_at = datetime.now(timezone.utc)

    # Cost anomaly detection (>3x estimate and > ₹100)
    if reserved > 0 and actual_inr > max(100.0, reserved * 3.0):
        db.add(
            Incident(
                tenant_id=entry.tenant_id,
                severity="high",
                category="cost_anomaly",
                title="AI execution cost exceeded 3x reservation estimate",
                details_json={
                    "reservation_id": reservation_id,
                    "reserved_inr": reserved,
                    "actual_inr": actual_inr,
                    "agent_id": entry.agent_id,
                },
            )
        )
    await db.flush()
    return entry
