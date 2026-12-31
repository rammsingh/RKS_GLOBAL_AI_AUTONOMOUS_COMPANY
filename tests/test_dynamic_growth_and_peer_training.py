"""Tests for Dynamic Startup Growth Model (Jan -> M12 Hiring/Reinvestment) & Agent-to-Agent Peer Training."""

from httpx import ASGITransport, AsyncClient
import pytest

from backend.main import create_app


async def _bootstrap_and_login(client: AsyncClient) -> dict[str, str]:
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
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest.mark.asyncio
async def test_dynamic_monthly_growth_model_and_peer_training_cycle(isolated_db):
    app = create_app()
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            h01 = await _bootstrap_and_login(client)

            # 1. Verify default 12-month dynamic schedule in Revenue Command Center
            rc = (await client.get("/api/v1/revenue/command-center", headers=h01)).json()
            plan = rc["year1_operating_plan"]
            assert plan["starting_team"]["freshers_count"] == 10
            assert plan["starting_team"]["leads_count"] == 2
            assert plan["starting_team"]["total_humans"] == 13
            assert len(plan["monthly_schedule"]) == 12
            assert plan["monthly_schedule"][0]["month"] == "Jan"
            assert plan["monthly_schedule"][5]["funding_milestone"].startswith("6-Month Window")
            assert plan["monthly_schedule"][11]["agents_per_fresher"] == 100
            assert plan["monthly_schedule"][11]["funding_milestone"].startswith("12-Month Window")

            # 2. Verify custom Founder simulation (₹1,00,000 initial pool + 80% recurring reinvestment)
            sim = await client.post(
                "/api/v1/enterprise/growth-model/simulate",
                json={
                    "initial_freshers": 10,
                    "initial_leads": 2,
                    "monthly_fresher_adds": 10,
                    "monthly_lead_adds": 2.0,
                    "initial_ai_budget_inr": 100000.0,
                    "reinvest_recurring_pct": 80.0,
                    "target_final_leverage": 100,
                },
                headers=h01,
            )
            assert sim.status_code == 200
            sim_data = sim.json()
            assert sim_data["month12_checkpoint"]["freshers"] == 120
            assert sim_data["month12_checkpoint"]["ai_reinvestment_pool_inr"] > 100000.0

            # 3. Verify controlled Agent-to-Agent Peer Training Cycle (1:10 -> 1:100 leverage)
            pt = await client.post(
                "/api/v1/enterprise/peer-training/run",
                json={"mentor_agent_code": "MGT-001", "target_department": "SAL", "max_trainees": 10},
                headers=h01,
            )
            assert pt.status_code == 200
            pt_data = pt.json()
            assert pt_data["mentor_agent"] == "MGT-001"
            assert pt_data["trainees_updated"] == 10
            assert pt_data["training_cost_inr"] == 0.0
            assert pt_data["memory_entry_id"] is not None
