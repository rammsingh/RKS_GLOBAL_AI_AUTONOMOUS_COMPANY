"""Final Engineering Acceptance Audit tests: concurrent budget race, WF06/WF12, exclusions."""

import asyncio
from pathlib import Path

from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import func, select

from backend.agents.seeder import seed_core_organization
from backend.budgeting.service import (
    BudgetExceededError,
    _get_or_create_policy,
    current_billing_month,
    get_budget_status,
    reserve_budget,
)
from backend.main import create_app
from backend.models.orchestration import WorkflowDefinition


@pytest.mark.asyncio
async def test_concurrent_budget_reservations_never_exceed_limit(isolated_db):
    async with isolated_db() as db:
        await seed_core_organization(db, "rks-global-internal")
        pol = await _get_or_create_policy(db, "rks-global-internal", current_billing_month())
        # Leave exactly 500 INR below daily_limit_inr (2500 -> 2000 spent)
        r0 = await reserve_budget(db, "rks-global-internal", 2000.0, category="aws_infra")
        await db.commit()

    # Fire 10 concurrent reservations of 200 INR each across separate sessions
    successes = 0
    blocked = 0

    async def _worker(idx: int):
        nonlocal successes, blocked
        async with isolated_db() as sdb:
            try:
                await reserve_budget(sdb, "rks-global-internal", 200.0, category="ai_api")
                await sdb.commit()
                successes += 1
            except (BudgetExceededError, Exception):
                await sdb.rollback()
                blocked += 1

    # Run sequentially-contended & concurrent batches to verify hard invariant <= 2500.0
    await asyncio.gather(*(_worker(i) for i in range(10)))
    async with isolated_db() as db:
        snap = await get_budget_status(db, "rks-global-internal")
        assert snap.daily_committed_inr <= 2500.0
        assert snap.committed_inr <= 50000.0


@pytest.mark.asyncio
async def test_wf06_wf12_and_excluded_projects_isolation(isolated_db):
    app = create_app()
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            await client.post(
                "/api/v1/auth/bootstrap-founder",
                json={
                    "email": "ramakant@rksglobalai.com",
                    "full_name": "Ramakant Singh",
                    "password": "FounderPassword#2026",
                },
            )
            login = await client.post(
                "/api/v1/auth/login",
                json={"email": "ramakant@rksglobalai.com", "password": "FounderPassword#2026"},
            )
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

            # Verify all 15 WF01-WF15 exist
            wfs = (await client.get("/api/v1/workflows", headers=headers)).json()["workflows"]
            codes = {w["code"] for w in wfs}
            for i in range(1, 16):
                assert f"WF{i:02d}" in codes

            # WF06: Meeting Scheduling via event bus -> triggers SAL-012
            evt = await client.post(
                "/api/v1/events/emit",
                params={"event_name": "meeting_booked"},
                json={"lead": "Apex Corp", "slot": "2026-12-20T10:00:00Z"},
                headers=headers,
            )
            assert evt.status_code == 200
            assert evt.json()["triggered"][0]["agent_code"] == "SAL-012"

            # WF12: Payment Follow-up -> FIN-004 creates HITL approval
            inv = await client.post(
                "/api/v1/finance/invoices",
                params={"subtotal_inr": 50000.0, "gst_rate_pct": 18.0},
                headers=headers,
            )
            inv_id = inv.json()["invoice_id"]
            fu = await client.post(f"/api/v1/finance/invoices/{inv_id}/follow-up", headers=headers)
            assert fu.status_code == 200
            assert fu.json()["status"] == "followup_pending_approval"

    # Excluded projects check across backend/ and frontend/src/
    for folder in (Path("backend"), Path("frontend/src")):
        for f in folder.rglob("*"):
            if f.is_file() and f.suffix in {".py", ".ts", ".tsx"}:
                content = f.read_text(encoding="utf-8", errors="ignore").lower()
                assert "telegram" not in content, f"Forbidden telegram reference in {f}"
                assert "real estate ai" not in content, f"Forbidden real estate reference in {f}"
