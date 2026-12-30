"""Module-Wise Comprehensive Unit Tests: Every Single Business Module M01 through M27."""

from httpx import ASGITransport, AsyncClient
import pytest

from backend.main import create_app


async def _setup_client(app) -> tuple[AsyncClient, dict[str, str]]:
    client = AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver")
    await client.__aenter__()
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
    return client, {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest.mark.asyncio
async def test_m01_executive_dashboard(isolated_db):
    app = create_app()
    async with app.router.lifespan_context(app):
        client, h = await _setup_client(app)
        try:
            assert (await client.get("/api/v1/dashboard/executive", headers=h)).status_code == 200
            cc = await client.get("/api/v1/revenue/command-center", headers=h)
            assert cc.status_code == 200
            assert cc.json()["annual_target_inr"] == 500000000.0
            ceo = await client.post("/api/v1/ceo/objectives", json={"objective": "Launch Wave-1 enterprise outreach", "execute_now": True}, headers=h)
            assert ceo.status_code == 200
            msn = await client.post("/api/v1/enterprise/missions", json={"objective": "Audit Q1 sales pipeline", "budget_inr": 25.0}, headers=h)
            assert msn.status_code == 201
            assert (await client.get("/api/v1/enterprise/execution-plan", headers=h)).status_code == 200
        finally:
            await client.__aexit__(None, None, None)


@pytest.mark.asyncio
async def test_m02_m03_m04_workforce_departments_and_registry(isolated_db):
    app = create_app()
    async with app.router.lifespan_context(app):
        client, h = await _setup_client(app)
        try:
            # M02 AI Workforce
            ag = await client.get("/api/v1/agents", headers=h)
            assert ag.status_code == 200 and ag.json()["total"] == 100
            assert (await client.get("/api/v1/enterprise/performance?limit=100", headers=h)).status_code == 200

            # M03 Departments
            deps = await client.get("/api/v1/departments", headers=h)
            assert deps.status_code == 200 and deps.json()["total_departments"] == 10
            assert (await client.post("/api/v1/departments/SAL/pause?paused=true", headers=h)).status_code == 200
            assert (await client.post("/api/v1/departments/SAL/pause?paused=false", headers=h)).status_code == 200
            assert (await client.post("/api/v1/departments/INVALID/pause?paused=true", headers=h)).status_code == 404

            # M04 Agent Registry & 12-Domain Skills
            mgt1 = await client.get("/api/v1/agents/MGT-001", headers=h)
            assert mgt1.status_code == 200 and len(mgt1.json()["tools"]) >= 1
            assert (await client.post("/api/v1/agents/SAL-002/pause?paused=true", headers=h)).status_code == 200
            assert (await client.post("/api/v1/agents/SAL-002/pause?paused=false", headers=h)).status_code == 200
            skills = await client.get("/api/v1/enterprise/skills", headers=h)
            skill_codes = {s["code"] for s in skills.json()["skills"]}
            assert skills.status_code == 200 and len(skill_codes) >= 18
            assert {"SKL-RESEARCH", "SKL-MARKETING", "SKL-MKT-AI-SEO", "SKL-MKT-COLD-EMAIL"}.issubset(skill_codes)
        finally:
            await client.__aexit__(None, None, None)


@pytest.mark.asyncio
async def test_m05_m06_m07_tasks_workflows_and_approvals(isolated_db):
    app = create_app()
    async with app.router.lifespan_context(app):
        client, h = await _setup_client(app)
        try:
            # M05 Tasks
            await client.post("/api/v1/ceo/objectives", json={"objective": "Prepare Fabric assessment proposal"}, headers=h)
            tasks = (await client.get("/api/v1/tasks", headers=h)).json()["tasks"]
            assert len(tasks) >= 1
            assert (await client.post(f"/api/v1/tasks/{tasks[0]['id']}/cancel", headers=h)).status_code == 200
            assert (await client.post("/api/v1/tasks/recover", headers=h)).status_code == 200

            # M06 Workflows & Events
            wfs = await client.get("/api/v1/workflows", headers=h)
            assert wfs.status_code == 200 and wfs.json()["total"] == 15
            assert (await client.post("/api/v1/scheduler/tick", headers=h)).status_code == 200
            assert (await client.post("/api/v1/events/emit?event_name=meeting_booked", json={"lead": "Contoso"}, headers=h)).status_code == 200
            assert (await client.post("/api/v1/events/emit?event_name=unknown_evt", json={}, headers=h)).status_code == 400

            # M07 Approval Inbox
            s2q_resp = await client.post("/api/v1/workflows/sales-to-quotation", json={"company_name": "Mod07 Corp", "industry": "IT", "country": "India", "contact_name": "Amit", "contact_email": "amit@mod07.in"}, headers=h)
            assert s2q_resp.status_code == 200
            s2q = s2q_resp.json()
            apps = (await client.get("/api/v1/approvals?status_filter=pending", headers=h)).json()["approvals"]
            assert any(a["id"] == s2q["approval_id"] for a in apps)
            assert (await client.post(f"/api/v1/approvals/{s2q['approval_id']}/decide", json={"decision": "approved", "comment": "M07 OK"}, headers=h)).status_code == 200
            assert len((await client.get(f"/api/v1/approvals/{s2q['approval_id']}/history", headers=h)).json()["history"]) >= 1
        finally:
            await client.__aexit__(None, None, None)


@pytest.mark.asyncio
async def test_m08_m09_m17_m18_crm_marketing_proposals_quotations(isolated_db):
    app = create_app()
    async with app.router.lifespan_context(app):
        client, h = await _setup_client(app)
        try:
            # M08 Sales CRM & Contracts
            res = (await client.post("/api/v1/workflows/sales-to-quotation", json={"company_name": "Beta SaaS", "industry": "SaaS", "country": "USA", "contact_name": "Dan", "contact_email": "dan@betasaas.com"}, headers=h)).json()
            assert (await client.get("/api/v1/crm/leads", headers=h)).json()["total"] >= 1
            ctr = await client.post("/api/v1/revenue/contracts", json={"title": "Beta Engagement", "revenue_engine_code": "ENG-01", "geography": "USA", "contract_value_inr": 2400000, "term_months": 24}, headers=h)
            assert ctr.status_code == 201 and ctr.json()["first_year_recognized_cap_inr"] == 1200000.0

            # M18 Proposals
            assert (await client.get("/api/v1/proposals", headers=h)).json()["total"] >= 1

            # M17 Quotations + PDF + Catalog + 5 Offers
            assert len((await client.get("/api/v1/revenue/offers", headers=h)).json()["offers"]) >= 5
            assert len((await client.get("/api/v1/catalog", headers=h)).json()["rate_cards"]) >= 1
            q = (await client.post("/api/v1/quotations", json={"title": "USD Migration Quote", "currency": "USD", "estimated_hours": 100, "hourly_rate_inr": 50}, headers=h)).json()
            assert (await client.post(f"/api/v1/quotations/{q['id']}/revise?discount_pct=5", headers=h)).json()["current_version"] == 2
            assert len((await client.get(f"/api/v1/quotations/{q['id']}/versions", headers=h)).json()["versions"]) == 2
            pdf = await client.get(f"/api/v1/quotations/{q['id']}/pdf", headers=h)
            assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF-1.4")

            # M09 Marketing
            assert (await client.post("/api/v1/workflows/marketing-content?campaign_name=Q1AI&channel=linkedin&topic=Fabric+AI", headers=h)).status_code == 200
            assert len((await client.get("/api/v1/campaigns", headers=h)).json()["campaigns"]) >= 1
            assert (await client.get("/api/v1/integrations/media-studio/status", headers=h)).status_code == 200
        finally:
            await client.__aexit__(None, None, None)


@pytest.mark.asyncio
async def test_m10_m11_m12_m16_delivery_databi_support_knowledge(isolated_db):
    app = create_app()
    async with app.router.lifespan_context(app):
        client, h = await _setup_client(app)
        try:
            # M10 Dev & M11 Data/BI
            dev_p = (await client.post("/api/v1/projects?name=Portal+Build&department_code=DEV", headers=h)).json()
            dat_p = (await client.post("/api/v1/projects?name=Fabric+Lakehouse&department_code=DAT", headers=h)).json()
            assert len((await client.get("/api/v1/projects", headers=h)).json()["projects"]) >= 2
            ms = (await client.post(f"/api/v1/enterprise/projects/{dev_p['id']}/milestones", json={"title": "Sprint 1", "budget_inr": 50000}, headers=h)).json()
            assert (await client.post(f"/api/v1/enterprise/milestones/{ms['id']}/qa-accept", json={"qa_summary": "No tests", "tests_passed": 0}, headers=h)).status_code == 422
            assert (await client.post(f"/api/v1/enterprise/milestones/{ms['id']}/qa-accept", json={"qa_summary": "19 passed", "tests_passed": 19, "customer_accepted": True}, headers=h)).status_code == 200
            assert dat_p["department_code"] == "DAT"

            # M12 Support, Onboarding & Customer Success
            onb = (await client.post("/api/v1/workflows/client-onboarding?company_name=Delta+Corp&primary_contact=Kiran&billing_email=kiran@delta.com", headers=h)).json()
            assert (await client.post("/api/v1/support/tickets?requester_name=Kiran&requester_contact=kiran@delta.com&channel=email&subject=API+Help&description=Need+token+guide", headers=h)).status_code == 200
            assert len((await client.get("/api/v1/support/tickets", headers=h)).json()["tickets"]) >= 1
            assert len((await client.get("/api/v1/customers", headers=h)).json()["customers"]) >= 1
            assert (await client.post("/api/v1/enterprise/customer-success", json={"customer_id": onb["customer_id"], "health_score": 92, "sla_status": "green", "active_subscription_mrr_inr": 75000}, headers=h)).status_code == 201
            # Repeat call updates in place cleanly (upsert)
            assert (await client.post("/api/v1/enterprise/customer-success", json={"customer_id": onb["customer_id"], "health_score": 95, "sla_status": "green", "active_subscription_mrr_inr": 80000}, headers=h)).status_code == 201
            assert len((await client.get("/api/v1/enterprise/customer-success", headers=h)).json()["accounts"]) == 1

            # M16 Knowledge & 4-Layer Memory
            assert (await client.post("/api/v1/knowledge/ingest?title=Bad&content=hello&trust_level=bogus", headers=h)).status_code == 400
            assert (await client.post("/api/v1/knowledge/ingest?title=Fabric+SOP&content=OneLake+Delta+Medallion+architecture&trust_level=verified_internal", headers=h)).status_code == 200
            assert len((await client.get("/api/v1/knowledge/search?q=OneLake+Medallion", headers=h)).json()["results"]) >= 1
            mem = await client.post("/api/v1/enterprise/memory", json={"title": "Key Policy", "raw_text": "Redacts token AIzaSyFakeKey12345678901234567890", "layer": "L3_KNOWLEDGE", "partition": "decisions"}, headers=h)
            assert mem.status_code == 201
            assert (await client.post("/api/v1/enterprise/memory/purge", headers=h)).status_code == 200
        finally:
            await client.__aexit__(None, None, None)


@pytest.mark.asyncio
async def test_m13_m14_m15_m19_m20_m21_m22_m23_m24_m25_m26_m27_remaining_modules(isolated_db):
    app = create_app()
    async with app.router.lifespan_context(app):
        client, h = await _setup_client(app)
        try:
            # M13 Finance
            inv = (await client.post("/api/v1/finance/invoices?subtotal_inr=50000", headers=h)).json()
            assert (await client.get("/api/v1/finance/invoices", headers=h)).status_code == 200
            assert (await client.post(f"/api/v1/approvals/{inv['approval_id']}/decide", json={"decision": "approved", "comment": "CA OK"}, headers=h)).status_code == 200
            assert (await client.post(f"/api/v1/finance/invoices/{inv['invoice_id']}/verify-and-issue?approval_id={inv['approval_id']}", headers=h)).json()["status"] == "issued"
            assert (await client.post(f"/api/v1/finance/invoices/{inv['invoice_id']}/record-payment?payment_ref=UTR-01", headers=h)).json()["status"] == "paid"

            # M14 HR
            assert (await client.post("/api/v1/workflows/recruitment?job_title=AI+Eng&department_code=DEV&candidate_name=Riya&candidate_email=riya@ex.com&resume_text=Python+FastAPI+SQL+LangGraph", headers=h)).status_code == 200
            assert len((await client.get("/api/v1/hr/overview", headers=h)).json()["candidates"]) >= 1

            # M15 Research & OPC
            assert len((await client.get("/api/v1/products", headers=h)).json()["products"]) >= 1
            assert len((await client.get("/api/v1/opc-compliance", headers=h)).json()["items"]) >= 1

            # M19 Models & M20 Budget
            assert len((await client.get("/api/v1/models/providers", headers=h)).json()["providers"]) >= 4
            assert (await client.get("/api/v1/models/usage", headers=h)).status_code == 200
            assert (await client.get("/api/v1/budget/status", headers=h)).json()["hard_limit_inr"] == 50000.0
            assert (await client.get("/api/v1/budget/ledger", headers=h)).status_code == 200
            assert (await client.post("/api/v1/budget/override", json={"enabled": True, "reason": "Stage-1 test"}, headers=h)).status_code == 200

            # M21 Audit & Incidents
            assert len((await client.get("/api/v1/audit/logs", headers=h)).json()["logs"]) >= 1
            assert (await client.get("/api/v1/incidents", headers=h)).status_code == 200

            # M22 Integrations
            assert len((await client.get("/api/v1/integrations", headers=h)).json()["integrations"]) >= 5
            assert (await client.post("/api/v1/integrations/unknown_code/health", headers=h)).status_code == 404

            # M23 System Health & Kill Switch
            assert (await client.get("/health")).status_code == 200
            assert (await client.get("/ready")).status_code == 200
            assert (await client.get("/metrics")).status_code == 200
            assert (await client.get("/api/v1/system/health", headers=h)).status_code == 200
            assert (await client.post("/api/v1/system/emergency-stop", json={"enabled": False, "reason": "Clear"}, headers=h)).status_code == 200

            # M24 Settings (Org + Employees + 10 Seats)
            org = (await client.get("/api/v1/auth/organization", headers=h)).json()
            assert org["total_supervisory_seats"] == 10 and org["actual_employee_count"] == 1

            # M25 ADM & M26/27 Training Guide
            assert (await client.get("/api/v1/adm/overview", headers=h)).json()["module_id"] == "ADM"
            tg = await client.get("/api/v1/adm/training-guide", headers=h)
            assert tg.status_code == 200 and len(tg.json()["content"]) > 500
            tg_dl = await client.get("/api/v1/adm/training-guide?download=true", headers=h)
            assert tg_dl.status_code == 200 and "RKS_Command_Center_Training_Manual.md" in tg_dl.headers.get("content-disposition", "")
        finally:
            await client.__aexit__(None, None, None)
