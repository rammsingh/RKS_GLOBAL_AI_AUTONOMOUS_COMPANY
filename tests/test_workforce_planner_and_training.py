"""Tests for Automated Workforce Demand Analyzer (Freshers/2Y/5Y Leads), Hiring Alerts & 15-Day Training Manual."""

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
async def test_automated_workforce_planner_hiring_alert_and_training_manual(isolated_db):
    app = create_app()
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            h01 = await _bootstrap_and_login(client)

            # 1. Analyze demand based on live DB (1 active Founder -> recommends 10 Freshers + 2 Leads across pods)
            wp = await client.get("/api/v1/enterprise/workforce-plan", headers=h01)
            assert wp.status_code == 200
            wp_data = wp.json()
            assert wp_data["headcount_needed_summary"]["by_experience"]["0-1 yr (Fresher)"] == 10
            assert wp_data["headcount_needed_summary"]["by_experience"]["5-10 yr (Lead)"] == 2
            assert wp_data["headcount_needed_summary"]["target_onboarding_sla"] == "10-15 Days"
            assert any(r["role_key"] == "FRESH-SAL-0Y" for r in wp_data["recommendations"])

            # 2. Simulate growing leads + active projects -> demand automatically recommends 2-Year specialists too
            for cname, country, person, email in [
                ("Alpha Fabric Corp", "India", "Alice Mehta", "alice@alpha.in"),
                ("Beta BI Corp", "UK", "Bob Patel", "bob@beta.co.uk"),
                ("Gamma AI Corp", "USA", "Carol Reed", "carol@gamma.us"),
            ]:
                r_s2q = await client.post(
                    "/api/v1/workflows/sales-to-quotation",
                    json={"company_name": cname, "industry": "IT", "country": country, "contact_name": person, "contact_email": email},
                    headers=h01,
                )
                assert r_s2q.status_code == 200
            assert (await client.post("/api/v1/projects", params={"name": "Fabric Lakehouse Migration", "department_code": "DAT"}, headers=h01)).status_code == 200
            assert (await client.post("/api/v1/projects", params={"name": "Custom FastAPI AI Portal", "department_code": "DEV"}, headers=h01)).status_code == 200

            wp2 = (await client.get("/api/v1/enterprise/workforce-plan", headers=h01)).json()
            assert wp2["headcount_needed_summary"]["by_experience"]["2 yr"] == 6

            # 3. Automated staffing cycle picks top P0 need, notifies H01, drafts JD+Approval, and generates 15-Day Training Manual
            auto = await client.post("/api/v1/enterprise/workforce-plan/auto-cycle", headers=h01)
            assert auto.status_code == 200
            auto_data = auto.json()
            assert auto_data["triggered"] is True
            pack = auto_data["dispatched_pack"]
            assert pack["notification_id"]
            assert pack["job_opening_id"]
            assert pack["approval_id"]
            assert pack["training_doc_memory_id"]
            assert "15-Day Onboarding & Role Training Manual" in pack["training_markdown"]

            # 4. Generate custom 2-Year Role Training pack & download clean .md file
            gen_mid = await client.post(
                "/api/v1/enterprise/workforce-plan/generate-onboarding",
                json={"role_key": "MID-DAT-2Y", "candidate_name": "Rohan Kumar", "headcount": 2, "create_jd_approval": True},
                headers=h01,
            )
            assert gen_mid.status_code == 201
            mem_id = gen_mid.json()["training_doc_memory_id"]
            dl = await client.get(f"/api/v1/enterprise/workforce-plan/training-doc/{mem_id}/download", headers=h01)
            assert dl.status_code == 200
            assert "Rohan Kumar" in dl.text and "Power BI" in dl.text

            # 5. Verify live Rolling Next 15-Day Advance Plan + Updated Training Guide SOPs
            plan15 = await client.get("/api/v1/enterprise/next-15-days-plan", headers=h01)
            assert plan15.status_code == 200
            p_data = plan15.json()
            assert len(p_data["blocks"]) == 5
            assert p_data["blocks"][0]["window"].startswith("Days 1-3")
            assert p_data["blocks"][4]["window"].startswith("Days 13-15")

            guide = await client.get("/api/v1/adm/training-guide", headers=h01)
            assert guide.status_code == 200
            assert "Step-by-Step" in guide.json()["content"]
            assert "Rolling Next 15-Day Execution Blueprint" in guide.json()["content"]
