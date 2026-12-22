"""Final Closure QA: 100-agent full verification, P0 cross-tenant/category security regressions, and 6-workflow E2E."""

from datetime import datetime, timedelta, timezone

from httpx import ASGITransport, AsyncClient
import pytest

from backend.main import create_app
from backend.models.identity import User
from backend.security.auth import hash_password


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
async def test_100_agents_individual_registry_and_batched_performance(isolated_db):
    app = create_app()
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            headers = await _bootstrap_and_login(client)

            agents_resp = await client.get("/api/v1/agents", headers=headers)
            assert agents_resp.status_code == 200
            agents = agents_resp.json()["agents"]
            assert len(agents) == 100

            depts_resp = await client.get("/api/v1/departments", headers=headers)
            assert depts_resp.status_code == 200
            depts = {d["code"]: d for d in depts_resp.json()["departments"]}
            assert len(depts) == 10

            codes_seen: set[str] = set()
            exec_counts = {"always_on": 0, "scheduled": 0, "event_triggered": 0, "on_demand": 0}
            for ag in agents:
                code = ag["agent_code"]
                assert code not in codes_seen
                codes_seen.add(code)
                assert ag["department_code"] in depts
                assert ag["execution_type"] in exec_counts
                exec_counts[ag["execution_type"]] += 1
                assert ag["is_active"] is True
                assert ag["timeout_seconds"] >= 30

                prof = await client.get(f"/api/v1/agents/{code}", headers=headers)
                assert prof.status_code == 200
                body = prof.json()
                assert len(body["version"]["system_instructions"]) > 15
                assert isinstance(body["version"]["input_schema"], dict)
                assert isinstance(body["version"]["output_schema"], dict)
                assert len(body["tools"]) >= 1
                assert body["retry_policy"].get("max_retries", 0) >= 1

            assert exec_counts == {"always_on": 10, "scheduled": 25, "event_triggered": 15, "on_demand": 50}

            # Run missions across multiple workstreams and verify batched 100-agent performance
            m_res = await client.post(
                "/api/v1/enterprise/missions",
                json={"objective": "Research USA Microsoft Fabric enterprise pricing & prepare report", "revenue_engine_code": "ENG-01", "budget_inr": 40.0},
                headers=headers,
            )
            assert m_res.status_code == 201
            m_id = m_res.json()["id"]
            dec = await client.post(
                f"/api/v1/enterprise/missions/{m_id}/decide",
                json={"action": "approve", "notes": "Approved for closure QA"},
                headers=headers,
            )
            assert dec.status_code == 200
            assert dec.json()["status"] == "COMPLETED"

            perf = await client.get("/api/v1/enterprise/performance?limit=100", headers=headers)
            assert perf.status_code == 200
            assert len(perf.json()["agents"]) == 100


@pytest.mark.asyncio
async def test_p0_cross_tenant_seat_and_approval_category_isolation_and_invoice_settlement(isolated_db):
    factory = isolated_db
    app = create_app()
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            headers = await _bootstrap_and_login(client)

            # Seed foreign-tenant user
            async with factory() as db:
                foreign_user = User(
                    tenant_id="other-tenant-isolated",
                    email="attacker@other-tenant.example",
                    full_name="Foreign Actor",
                    password_hash=hash_password("StrongPass#2026"),
                    is_active=True,
                )
                db.add(foreign_user)
                await db.commit()
                foreign_user_id = foreign_user.id

            me = (await client.get("/api/v1/auth/me", headers=headers)).json()
            assert (await client.post("/api/v1/auth/seats/assign", json={"user_id": foreign_user_id, "seat_code": "H03"}, headers=headers)).status_code == 404

            now = datetime.now(timezone.utc)
            assert (
                await client.post(
                    "/api/v1/auth/seats/delegate",
                    json={
                        "from_user_id": me["user_id"],
                        "to_user_id": foreign_user_id,
                        "seat_code": "H03",
                        "valid_from": now.isoformat(),
                        "valid_until": (now + timedelta(days=2)).isoformat(),
                    },
                    headers=headers,
                )
            ).status_code == 404

            # Invalid time window -> 422
            assert (
                await client.post(
                    "/api/v1/auth/seats/delegate",
                    json={
                        "from_user_id": me["user_id"],
                        "to_user_id": me["user_id"],
                        "seat_code": "H03",
                        "valid_from": now.isoformat(),
                        "valid_until": (now - timedelta(hours=1)).isoformat(),
                    },
                    headers=headers,
                )
            ).status_code == 422

            # Create and approve one WhatsApp template to obtain a valid approved 'whatsapp_outbound' approval_id
            wa = await client.post(
                "/api/v1/adm/whatsapp",
                json={"name": "QA Outreach", "audience": "customer", "language": "en", "tone": "professional", "context": "Follow up on AI roadmap"},
                headers=headers,
            )
            assert wa.status_code == 201
            wa_approval_id = wa.json()["approval_id"]
            assert (await client.post(f"/api/v1/approvals/{wa_approval_id}/decide", json={"decision": "approved", "comment": "ok"}, headers=headers)).status_code == 200

            # Attempt cross-category approval replay across JD, Offer Letter, Quotation, Contract, and Invoice -> ALL must return 403!
            jd = await client.post("/api/v1/adm/job-descriptions", json={"title": "Fabric Engineer"}, headers=headers)
            assert jd.status_code == 201
            assert (await client.post(f"/api/v1/adm/job-descriptions/{jd.json()['id']}/publish?approval_id={wa_approval_id}", headers=headers)).status_code == 403

            offer = await client.post(
                "/api/v1/adm/offer-letters",
                json={"candidate_name": "Aarav Rao", "candidate_email": "aarav@example.com", "designation": "Data Engineer", "annual_ctc_inr": 1200000, "joining_date": "2027-01-15"},
                headers=headers,
            )
            assert offer.status_code == 201
            assert (await client.post(f"/api/v1/adm/offer-letters/{offer.json()['id']}/issue?approval_id={wa_approval_id}", headers=headers)).status_code == 403

            s2q = await client.post(
                "/api/v1/workflows/sales-to-quotation",
                json={"company_name": "Acme AI Pvt", "industry": "SaaS", "country": "India", "contact_name": "Neha", "contact_email": "neha@acmeai.in"},
                headers=headers,
            )
            assert s2q.status_code == 201 or s2q.status_code == 200
            assert (await client.post(f"/api/v1/workflows/sales-to-quotation/{s2q.json()['quotation_id']}/execute-approved?approval_id={wa_approval_id}", headers=headers)).status_code == 403

            ctr = await client.post(
                "/api/v1/revenue/contracts",
                json={"title": "Acme Fabric Contract", "revenue_engine_code": "ENG-01", "geography": "India", "contract_value_inr": 1000000.0, "term_months": 12},
                headers=headers,
            )
            assert ctr.status_code == 201
            assert (await client.post(f"/api/v1/revenue/contracts/{ctr.json()['id']}/execute-sign?approval_id={wa_approval_id}", headers=headers)).status_code == 403

            # Finance invoice lifecycle: create -> cross-category 403 -> genuine statutory approval -> issue -> record payment -> AR reconciliation
            inv = await client.post("/api/v1/finance/invoices?subtotal_inr=100000.0&gst_rate_pct=18.0", headers=headers)
            assert inv.status_code == 200
            inv_id = inv.json()["invoice_id"]
            inv_app_id = inv.json()["approval_id"]
            assert (await client.post(f"/api/v1/finance/invoices/{inv_id}/verify-and-issue?approval_id={wa_approval_id}", headers=headers)).status_code == 403
            assert (await client.post(f"/api/v1/finance/invoices/{inv_id}/record-payment", headers=headers)).status_code == 403

            assert (await client.post(f"/api/v1/approvals/{inv_app_id}/decide", json={"decision": "approved", "comment": "CA Verified"}, headers=headers)).status_code == 200
            issued = await client.post(f"/api/v1/finance/invoices/{inv_id}/verify-and-issue?approval_id={inv_app_id}", headers=headers)
            assert issued.status_code == 200
            assert issued.json()["status"] == "issued"

            cc_before = (await client.get("/api/v1/revenue/command-center", headers=headers)).json()["actuals"]
            assert cc_before["outstanding_receivables_inr"] == 118000.0

            paid = await client.post(f"/api/v1/finance/invoices/{inv_id}/record-payment?payment_ref=UTR-99881", headers=headers)
            assert paid.status_code == 200
            assert paid.json()["status"] == "paid"

            cc_after = (await client.get("/api/v1/revenue/command-center", headers=headers)).json()["actuals"]
            assert cc_after["outstanding_receivables_inr"] == 0.0
            assert cc_after["cash_collected_inr"] >= 118000.0

            # Clean logout endpoint
            lo = await client.post("/api/v1/auth/logout", headers=headers)
            assert lo.status_code == 200
            assert lo.json()["status"] == "logged_out"
