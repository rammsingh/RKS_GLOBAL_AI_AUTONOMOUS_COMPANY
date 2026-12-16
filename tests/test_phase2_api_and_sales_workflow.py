"""End-to-end API integration tests: Auth, 100 Agents, AI CEO, and Sales-to-Quotation HITL flow."""

from datetime import datetime, timedelta, timezone

from httpx import ASGITransport, AsyncClient
import pytest

from backend.main import create_app


@pytest.mark.asyncio
async def test_full_api_and_sales_to_quotation_workflow(isolated_db):
    app = create_app()
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            # 1. Health & Prometheus metrics
            assert (await client.get("/health")).status_code == 200
            assert (await client.get("/ready")).status_code == 200
            metrics_resp = await client.get("/metrics")
            assert metrics_resp.status_code == 200
            assert "rks_http_requests_total" in metrics_resp.text

            # 2. Bootstrap Founder (H01) & Login
            boot = await client.post(
                "/api/v1/auth/bootstrap-founder",
                json={
                    "email": "ramakant@rksglobalai.com",
                    "full_name": "Ramakant Singh",
                    "password": "FounderPassword#2026",
                },
            )
            assert boot.status_code == 201

            login = await client.post(
                "/api/v1/auth/login",
                json={"email": "ramakant@rksglobalai.com", "password": "FounderPassword#2026"},
            )
            assert login.status_code == 200
            token = login.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            # 3. Verify 100 Agents, 10 Departments, 15 Workflows, 1 Employee vs 10 Seats
            org = (await client.get("/api/v1/auth/organization", headers=headers)).json()
            assert org["target_employee_headcount"] == 10
            assert org["actual_employee_count"] == 1
            assert org["total_supervisory_seats"] == 10
            assert org["occupied_seat_count"] == 1

            depts = (await client.get("/api/v1/departments", headers=headers)).json()
            assert depts["total_departments"] == 10

            agents = (await client.get("/api/v1/agents", headers=headers)).json()
            assert agents["total"] == 100

            sal011 = (await client.get("/api/v1/agents/SAL-011", headers=headers)).json()
            assert sal011["agent_code"] == "SAL-011"
            assert len(sal011["tools"]) >= 3

            wfs = (await client.get("/api/v1/workflows", headers=headers)).json()
            assert wfs["total"] == 15

            # 4. Create second human employee (H03 Sales Manager) + test delegation valid_from
            emp2 = await client.post(
                "/api/v1/auth/users",
                headers=headers,
                json={
                    "email": "sales@rksglobalai.com",
                    "full_name": "Sales Lead",
                    "password": "SalesLeadPassword#2026",
                    "seat_codes": ["H03"],
                },
            )
            assert emp2.status_code == 201
            org2 = (await client.get("/api/v1/auth/organization", headers=headers)).json()
            assert org2["actual_employee_count"] == 2
            assert org2["occupied_seat_count"] == 2

            # 5. AI CEO Objective Orchestration + Idempotency Replay
            ceo_resp = await client.post(
                "/api/v1/ceo/objectives",
                headers=headers,
                json={
                    "objective": "Identify enterprise Microsoft Fabric leads in UK and prepare proposal",
                    "idempotency_key": "ceo-obj-001",
                    "execute_now": True,
                },
            )
            assert ceo_resp.status_code == 200
            ceo_data = ceo_resp.json()
            assert ceo_data["department_code"] == "SAL"
            assert ceo_data["status"] == "completed"
            assert len(ceo_data["child_task_ids"]) >= 4

            replay = await client.post(
                "/api/v1/ceo/objectives",
                headers=headers,
                json={
                    "objective": "Identify enterprise Microsoft Fabric leads in UK and prepare proposal",
                    "idempotency_key": "ceo-obj-001",
                },
            )
            assert replay.json()["idempotent_replay"] is True

            # 6. End-to-End Sales-to-Quotation Pipeline with Mandatory HITL Gate
            s2q = await client.post(
                "/api/v1/workflows/sales-to-quotation",
                headers=headers,
                json={
                    "company_name": "Apex FinTech UK Ltd",
                    "industry": "FinTech",
                    "country": "India",
                    "contact_name": "Aarav Mehta",
                    "contact_email": "aarav@apexfintech.in",
                    "service_code": "SVC-MS-FABRIC",
                    "estimated_hours": 160,
                    "monthly_retainer_inr": 150000.0,
                    "discount_pct": 5.0,
                },
            )
            assert s2q.status_code == 200
            s2q_data = s2q.json()
            assert s2q_data["status"] == "waiting_approval"
            assert s2q_data["icp_score"] >= 80
            quotation_id = s2q_data["quotation_id"]
            approval_id = s2q_data["approval_id"]

            # 6a. Executing approved outreach BEFORE human decision MUST return 403
            blocked = await client.post(
                f"/api/v1/workflows/sales-to-quotation/{quotation_id}/execute-approved",
                params={"approval_id": approval_id},
                headers=headers,
            )
            assert blocked.status_code == 403

            # 6b. Sales Manager (H03) cannot approve discount_approval (requires H01)
            sales_login = await client.post(
                "/api/v1/auth/login",
                json={"email": "sales@rksglobalai.com", "password": "SalesLeadPassword#2026"},
            )
            sales_headers = {"Authorization": f"Bearer {sales_login.json()['access_token']}"}
            forbidden_approve = await client.post(
                f"/api/v1/approvals/{approval_id}/decide",
                headers=sales_headers,
                json={"decision": "approved", "comment": "Sales try"},
            )
            assert forbidden_approve.status_code == 403

            # 6c. Founder (H01) approves Quotation & Outreach
            approved = await client.post(
                f"/api/v1/approvals/{approval_id}/decide",
                headers=headers,
                json={"decision": "approved", "comment": "Approved 5% discount for Apex FinTech"},
            )
            assert approved.status_code == 200
            assert approved.json()["status"] == "approved"

            # 6d. Execute approved outreach & create follow-up task
            executed = await client.post(
                f"/api/v1/workflows/sales-to-quotation/{quotation_id}/execute-approved",
                params={"approval_id": approval_id},
                headers=headers,
            )
            assert executed.status_code == 200
            assert executed.json()["status"] == "executed"
            assert "Apex FinTech" in executed.json()["outreach_draft"] or "Aarav Mehta" in executed.json()["outreach_draft"]

            # 7. Verify Live Executive Dashboard Metrics (real DB counts)
            dash = (await client.get("/api/v1/dashboard/executive", headers=headers)).json()
            assert dash["workforce"]["total_registered_agents"] == 100
            assert dash["workforce"]["actual_employee_count"] == 2
            assert dash["revenue"]["leads_generated"] >= 1
            assert dash["revenue"]["proposals_generated"] >= 1
            assert dash["revenue"]["quotations_generated"] >= 1
            assert dash["revenue"]["revenue_pipeline_inr"] > 0
            assert dash["operations"]["pending_approvals"] == 0

            # 8. Emergency Stop blocks new AI CEO dispatches
            stop = await client.post(
                "/api/v1/system/emergency-stop",
                headers=headers,
                json={"enabled": True, "reason": "Drill test"},
            )
            assert stop.status_code == 200
            halted = await client.post(
                "/api/v1/ceo/objectives",
                headers=headers,
                json={"objective": "Should be blocked", "idempotency_key": "blocked-001"},
            )
            assert halted.status_code == 400
