"""End-to-end tests for RND-008 Global Market Research Agent -> Executive Director (H01) assignment and decisions."""

from httpx import ASGITransport, AsyncClient
import pytest

from backend.main import create_app


@pytest.mark.asyncio
async def test_market_research_engine_and_executive_director_decisions(isolated_db):
    app = create_app()
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            await client.post(
                "/api/v1/auth/bootstrap-founder",
                json={
                    "email": "founder@rksglobalai.com",
                    "full_name": "Ramakant Singh",
                    "password": "FounderPassword#2026",
                },
            )
            login = await client.post(
                "/api/v1/auth/login",
                json={"email": "founder@rksglobalai.com", "password": "FounderPassword#2026"},
            )
            f_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

            # 1. Verify RND-008 is dedicated to H01 (Executive Director / Founder) with MGT-001 manager & schedule enabled
            dash = await client.get("/api/v1/enterprise/market-research", headers=f_headers)
            assert dash.status_code == 200
            agent_info = dash.json()["assigned_agent"]
            assert agent_info["agent_code"] == "RND-008"
            assert agent_info["supervisor_seat_code"] == "H01"
            assert agent_info["manager_agent_code"] == "MGT-001"
            assert agent_info["execution_type"] == "scheduled"
            assert agent_info["schedule_enabled"] is True

            # Verify total 100 agents invariant preserved
            agents_resp = await client.get("/api/v1/agents", headers=f_headers)
            assert agents_resp.json()["total"] == 100

            # 2. Run World-Market Radar Scan (voice AI, Fabric BI, WhatsApp CRM, Astro AI)
            radar = await client.post(
                "/api/v1/enterprise/market-research/run",
                headers=f_headers,
                json={"run_global_radar": True, "target_budget_inr": 100000.0},
            )
            assert radar.status_code == 201
            assert radar.json()["assigned_agent"] == "RND-008"
            assert radar.json()["supervisor_seat"] == "H01"
            assert radar.json()["reports_created"] == 4

            # 3. Analyze custom ideas (Algo Trading + Custom AI idea)
            algo = await client.post(
                "/api/v1/enterprise/market-research/run",
                headers=f_headers,
                json={
                    "run_global_radar": False,
                    "topic": "Algo Trading AI Copilot",
                    "product_type": "FinTech AI SaaS",
                    "target_budget_inr": 100000.0,
                },
            )
            assert algo.status_code == 201
            algo_rep = algo.json()["reports"][0]
            assert "SEBI" in algo_rep["risk_and_compliance"]
            assert algo_rep["total_initial_investment_inr"] > 0
            assert algo_rep["revenue_scenarios"]["month_12_mrr_inr"] > 0
            assert len(algo_rep["growth_playbook"]) >= 3

            # 4. Executive Director (H01) approves a budget-fit Voice AI SaaS report -> creates Product + HITL Approval
            voice_report_id = radar.json()["reports"][0]["report_id"]
            decide_ok = await client.post(
                f"/api/v1/enterprise/market-research/{voice_report_id}/decide",
                headers=f_headers,
                json={"decision": "approve_mvp_track", "comment": "Proceed with lean MVP within INR 1L ceiling"},
            )
            assert decide_ok.status_code == 200
            assert decide_ok.json()["status"] == "approved_mvp_track"
            assert decide_ok.json()["linked_product_code"].startswith("PROD-")
            assert decide_ok.json()["linked_approval_id"] is not None

            # Verify Product was persisted & HITL Approval created for H01
            prods = (await client.get("/api/v1/products", headers=f_headers)).json()["products"]
            assert any(p["code"] == decide_ok.json()["linked_product_code"] for p in prods)
            approvals = (await client.get("/api/v1/approvals", headers=f_headers)).json()["approvals"]
            assert any(
                a["id"] == decide_ok.json()["linked_approval_id"] and a["assigned_seat_code"] == "H01"
                for a in approvals
            )

            # 5. Non-executive user (e.g. Sales Specialist) CANNOT authorize MVP launch spend (403 Forbidden)
            sp = await client.post(
                "/api/v1/auth/users",
                headers=f_headers,
                json={
                    "full_name": "Sales Rep",
                    "username": "sal.rep",
                    "email": "rep@rksglobalai.com",
                    "password": "RepPassword#2026",
                    "org_role": "specialist",
                    "department_code": "SAL",
                    "seat_codes": ["H03"],
                },
            )
            assert sp.status_code == 201
            sp_login = await client.post(
                "/api/v1/auth/login",
                json={"identifier": "sal.rep", "password": "RepPassword#2026"},
            )
            sp_headers = {"Authorization": f"Bearer {sp_login.json()['access_token']}"}
            denied = await client.post(
                f"/api/v1/enterprise/market-research/{algo_rep['report_id']}/decide",
                headers=sp_headers,
                json={"decision": "approve_mvp_track", "comment": "Unauthorized launch"},
            )
            assert denied.status_code == 403
