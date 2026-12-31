"""End-to-end tests for ClawCompany gap upgrades (4-Layer Memory, Missions, TAO, Skills, Perf) & 50-Crore Mission."""

from datetime import datetime, timedelta, timezone

from httpx import ASGITransport, AsyncClient
import pytest

from backend.main import create_app
from backend.models.enterprise import MemoryEntry, Mission


@pytest.mark.asyncio
async def test_clawcompany_upgrades_and_50cr_business_mission(isolated_db):
    app = create_app()
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            # 1. Bootstrap Founder (H01) and non-founder Sales (H03)
            await client.post(
                "/api/v1/auth/bootstrap-founder",
                json={
                    "email": "ramakant@rksglobalai.com",
                    "full_name": "Ramakant Singh",
                    "password": "FounderPassword#2026",
                },
            )
            f_login = await client.post(
                "/api/v1/auth/login",
                json={"email": "ramakant@rksglobalai.com", "password": "FounderPassword#2026"},
            )
            h01 = {"Authorization": f"Bearer {f_login.json()['access_token']}"}

            await client.post(
                "/api/v1/auth/users",
                headers=h01,
                json={
                    "email": "sales@rksglobalai.com",
                    "full_name": "Sales Lead",
                    "password": "SalesPassword#2026",
                    "seat_codes": ["H03"],
                },
            )
            s_login = await client.post(
                "/api/v1/auth/login",
                json={"email": "sales@rksglobalai.com", "password": "SalesPassword#2026"},
            )
            h03 = {"Authorization": f"Bearer {s_login.json()['access_token']}"}

            # Verify invariants: strictly 100 agents and 10 departments preserved
            assert (await client.get("/api/v1/agents", headers=h01)).json()["total"] == 100
            assert (await client.get("/api/v1/departments", headers=h01)).json()["total_departments"] == 10

            # 2. Four-Layer Memory: classification, secret redaction, dedup, versioning, founder isolation, purge
            denied_mem = await client.post(
                "/api/v1/enterprise/memory",
                headers=h03,
                json={"title": "Secret", "raw_text": "Private board rule", "access_scope": "founder_only"},
            )
            assert denied_mem.status_code == 403

            m1 = await client.post(
                "/api/v1/enterprise/memory",
                headers=h01,
                json={
                    "title": "Architecture Standard",
                    "raw_text": "Use FastAPI + PostgreSQL pgvector. Never expose sk-1234567890abcdefghijklmnop.",
                    "layer": "L3_KNOWLEDGE",
                    "partition": "tech_stack",
                },
            )
            assert m1.status_code == 201
            assert m1.json()["version"] == 1

            # Duplicate payload returns deduplicated=True
            m_dup = await client.post(
                "/api/v1/enterprise/memory",
                headers=h01,
                json={
                    "title": "Architecture Standard",
                    "raw_text": "Use FastAPI + PostgreSQL pgvector. Never expose sk-1234567890abcdefghijklmnop.",
                    "layer": "L3_KNOWLEDGE",
                    "partition": "tech_stack",
                },
            )
            assert m_dup.json()["deduplicated"] is True

            # Contradiction/update creates v2 and supersedes v1
            m_v2 = await client.post(
                "/api/v1/enterprise/memory",
                headers=h01,
                json={
                    "title": "Architecture Standard",
                    "raw_text": "Use FastAPI + PostgreSQL pgvector + Redis 7 queue.",
                    "layer": "L3_KNOWLEDGE",
                    "partition": "tech_stack",
                },
            )
            assert m_v2.json()["version"] == 2
            assert m_v2.json()["supersedes_id"] == m1.json()["id"]

            # Secret redaction + retention purge check
            async with isolated_db() as db:
                stored_v1 = await db.get(MemoryEntry, m1.json()["id"])
                assert stored_v1 is not None and "[REDACTED_SECRET]" in stored_v1.raw_text
                stored_v1.retention_until = datetime.now(timezone.utc) - timedelta(days=1)
                await db.commit()
            purged = await client.post("/api/v1/enterprise/memory/purge", headers=h01)
            assert purged.json()["purged"] >= 1

            # 3. 18+ Reusable Skills (12 Core + 6 High-Value Marketing Playbooks) & Durable Mission Lifecycle
            skills = (await client.get("/api/v1/enterprise/skills", headers=h01)).json()["skills"]
            assert len(skills) >= 18

            mission_res = await client.post(
                "/api/v1/enterprise/missions",
                headers=h01,
                json={
                    "objective": "Research UK Microsoft Fabric prospects and draft enterprise sales proposal",
                    "revenue_engine_code": "ENG-01",
                    "budget_inr": 40.0,
                    "require_human_approval": True,
                },
            )
            assert mission_res.status_code == 201
            msn = mission_res.json()
            assert msn["status"] == "AWAITING_APPROVAL"
            assert msn["assigned_agents"][0] == "MGT-001"
            assert msn["steps"][1]["tier"] == "department_lead"
            assert msn["steps"][0]["tao_phases"] == [
                "THINK",
                "SELECT_TOOL",
                "CHECK_PERMISSION",
                "EXECUTE",
                "OBSERVE",
                "VALIDATE",
                "COMPLETE",
            ]

            # Revision then Approval -> COMPLETED
            rev = await client.post(
                f"/api/v1/enterprise/missions/{msn['id']}/decide",
                headers=h01,
                json={"action": "revise", "notes": "Add Fabric migration hours"},
            )
            assert rev.json()["status"] == "REVISION_REQUESTED"
            assert rev.json()["revision_count"] == 1

            app_msn = await client.post(
                f"/api/v1/enterprise/missions/{msn['id']}/decide",
                headers=h01,
                json={"action": "approve", "notes": "Approved for delivery"},
            )
            assert app_msn.json()["status"] == "COMPLETED"

            # Crash recovery test for in-flight missions
            async with isolated_db() as db:
                db.add(
                    Mission(
                        tenant_id="rks-global-internal",
                        mission_code="MSN-CRASH-TEST",
                        objective="Simulate interrupted mission",
                        status="EXECUTING",
                    )
                )
                await db.commit()
            rec = await client.post("/api/v1/enterprise/missions/recover", headers=h01)
            assert rec.json()["recovered_missions"] >= 1

            # Measured Agent Performance reflects persisted execution
            perf = (await client.get("/api/v1/enterprise/performance?limit=100", headers=h01)).json()["agents"]
            mgt001_perf = next(a for a in perf if a["agent_code"] == "MGT-001")
            assert mgt001_perf["assigned_tasks"] >= 1
            assert mgt001_perf["completed_tasks"] >= 1

            # 4. ₹50 Crore Revenue Engines, 5 Offers, Multi-Year Contract Proration & Command Center
            rc_init = (await client.get("/api/v1/revenue/command-center", headers=h01)).json()
            assert rc_init["annual_target_inr"] == 500000000.0  # ₹50 Crore
            assert rc_init["year1_operating_plan"]["base_case_inr"] == 20000000.0
            assert rc_init["year1_operating_plan"]["starting_team"]["total_humans"] == 13
            fitnex = next(e for e in rc_init["engines"] if e["code"] == "FITNEX-INC")
            assert fitnex["is_incubated"] is True and fitnex["annual_target_inr"] == 0.0

            offers = (await client.get("/api/v1/revenue/offers", headers=h01)).json()["offers"]
            ent_offers = [o for o in offers if o["code"].startswith("OFFER-")]
            assert len(ent_offers) == 5

            # Multi-year 24-month ₹6 Cr contract -> FY1 cap strictly ₹3 Cr
            ctr = await client.post(
                "/api/v1/revenue/contracts",
                headers=h01,
                json={
                    "title": "2-Year UK Fabric Modernization Deal",
                    "revenue_engine_code": "ENG-01",
                    "geography": "UK",
                    "contract_value_inr": 60000000.0,
                    "term_months": 24,
                    "delivery_cost_inr": 10000000.0,
                },
            )
            assert ctr.status_code == 201
            ctr_data = ctr.json()
            assert ctr_data["first_year_recognized_cap_inr"] == 30000000.0
            assert ctr_data["status"] == "pending_approval"

            # Financial recognition blocked before contract signing approval (403)
            pre_fin = await client.post(
                f"/api/v1/revenue/contracts/{ctr_data['id']}/record-financials",
                headers=h01,
                json={"recognized_revenue_inr": 15000000.0},
            )
            assert pre_fin.status_code == 403

            # Non-founder cannot sign contract, Founder H01 approves -> signs
            await client.post(
                f"/api/v1/approvals/{ctr_data['approval_id']}/decide",
                headers=h01,
                json={"decision": "approved", "comment": "H01 contract approved"},
            )
            signed = await client.post(
                f"/api/v1/revenue/contracts/{ctr_data['id']}/execute-sign?approval_id={ctr_data['approval_id']}",
                headers=h01,
            )
            assert signed.json()["status"] == "signed"

            # Cannot recognize > FY1 prorated cap (₹3 Cr)
            over_cap = await client.post(
                f"/api/v1/revenue/contracts/{ctr_data['id']}/record-financials",
                headers=h01,
                json={"recognized_revenue_inr": 45000000.0},
            )
            assert over_cap.status_code == 422

            ok_fin = await client.post(
                f"/api/v1/revenue/contracts/{ctr_data['id']}/record-financials",
                headers=h01,
                json={"recognized_revenue_inr": 20000000.0, "cash_collected_inr": 10000000.0},
            )
            assert ok_fin.status_code == 200

            rc_after = (await client.get("/api/v1/revenue/command-center?geography=UK", headers=h01)).json()
            assert rc_after["actuals"]["signed_contract_tcv_inr"] == 60000000.0
            assert rc_after["actuals"]["booked_sales_fy1_inr"] == 30000000.0
            assert rc_after["actuals"]["recognized_revenue_inr"] == 20000000.0
            assert rc_after["actuals"]["cash_collected_inr"] == 10000000.0

            # 5. Delivery Milestones + QA Gate + 30-Day Execution Control Tower
            proj = await client.post(
                "/api/v1/projects?name=UK+Fabric+Rollout&department_code=DAT&scope_summary=Lakehouse",
                headers=h01,
            )
            proj_id = proj.json()["id"]
            ms = await client.post(
                f"/api/v1/enterprise/projects/{proj_id}/milestones",
                headers=h01,
                json={"title": "Bronze-Silver Medallion Pipeline", "budget_inr": 500000.0},
            )
            assert ms.status_code == 201
            ms_id = ms.json()["id"]

            # Require >= 1 passing QA check before customer acceptance
            bad_qa = await client.post(
                f"/api/v1/enterprise/milestones/{ms_id}/qa-accept",
                headers=h01,
                json={"qa_summary": "Not tested", "tests_passed": 0},
            )
            assert bad_qa.status_code == 422

            good_qa = await client.post(
                f"/api/v1/enterprise/milestones/{ms_id}/qa-accept",
                headers=h01,
                json={"qa_summary": "All SQL/Fabric assertions passed", "tests_passed": 12, "actual_cost_inr": 420000.0},
            )
            assert good_qa.json()["status"] == "accepted"

            roadmap = (await client.get("/api/v1/enterprise/execution-plan", headers=h01)).json()["items"]
            assert len(roadmap) == 12
            w3_first = next(r for r in roadmap if r["week_number"] == 3)
            upd = await client.patch(
                f"/api/v1/enterprise/execution-plan/{w3_first['id']}",
                headers=h01,
                json={"status": "completed", "evidence_summary": "Verified 20 enterprise targets"},
            )
            assert upd.json()["status"] == "completed"
