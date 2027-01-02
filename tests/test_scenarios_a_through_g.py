"""End-to-end validation of Business Scenarios A through G."""

from httpx import ASGITransport, AsyncClient
import pytest

from backend.approvals.service import assert_approved_at_execution, create_approval_request
from backend.budgeting.service import current_billing_month
from backend.core.database import get_session_factory
from backend.main import create_app
from backend.models.business import Campaign
from backend.models.commercial import Expense
from backend.models.workforce import Agent
from sqlalchemy import select


@pytest.mark.asyncio
async def test_all_seven_business_scenarios_a_to_g(isolated_db):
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

            # SCENARIO A — Sales Automation (Lead -> Research -> Qual -> CRM -> Proposal -> Quote -> HITL -> Outreach -> Follow-up)
            s_a = await client.post(
                "/api/v1/workflows/sales-to-quotation",
                headers=headers,
                json={
                    "company_name": "Britannia Data Ltd",
                    "industry": "FinTech",
                    "country": "UK",
                    "contact_name": "Oliver Grant",
                    "contact_email": "oliver@britanniadata.co.uk",
                    "service_code": "SVC-MS-FABRIC",
                    "estimated_hours": 120,
                    "monthly_retainer_inr": 100000.0,
                },
            )
            assert s_a.status_code == 200
            sa_data = s_a.json()
            assert (await client.post(
                f"/api/v1/approvals/{sa_data['approval_id']}/decide",
                headers=headers,
                json={"decision": "approved", "comment": "Approved Scenario A"},
            )).status_code == 200
            assert (await client.post(
                f"/api/v1/workflows/sales-to-quotation/{sa_data['quotation_id']}/execute-approved",
                params={"approval_id": sa_data["approval_id"]},
                headers=headers,
            )).json()["status"] == "executed"

            # SCENARIO B — Software Development + Production Deployment Approval Gate
            s_b = await client.post(
                "/api/v1/ceo/objectives",
                headers=headers,
                json={
                    "objective": "Build enterprise FastAPI software application and prepare code review + deployment plan",
                    "idempotency_key": "scen-b-dev",
                },
            )
            assert s_b.status_code == 200
            assert s_b.json()["department_code"] == "DEV"

            factory = get_session_factory()
            async with factory() as db:
                dev014 = await db.scalar(select(Agent).where(Agent.agent_code == "DEV-014"))
                deploy_app = await create_approval_request(
                    db=db,
                    tenant_id="rks-global-internal",
                    requesting_agent=dev014,
                    requested_action="Deploy release v1.0 to staging/production",
                    action_category="production_deploy",
                    business_reason="QA passed for Scenario B",
                    supporting_data={"tag": "v1.0.0"},
                )
                await db.commit()
                deploy_app_id = deploy_app.id
            with pytest.raises(PermissionError):
                async with factory() as db:
                    await assert_approved_at_execution(db, deploy_app_id)
            assert (await client.post(
                f"/api/v1/approvals/{deploy_app_id}/decide",
                headers=headers,
                json={"decision": "approved", "comment": "Founder approved deploy"},
            )).status_code == 200

            # SCENARIO C — Data Engineering (Assessment -> Fabric Architecture -> Quotation)
            s_c = await client.post(
                "/api/v1/ceo/objectives",
                headers=headers,
                json={
                    "objective": "Design Microsoft Fabric Lakehouse and Power BI semantic model migration",
                    "idempotency_key": "scen-c-dat",
                },
            )
            assert s_c.status_code == 200
            assert s_c.json()["department_code"] == "DAT"

            # SCENARIO D — Marketing Automation (Campaign + Social Publishing HITL Gate)
            async with factory() as db:
                mkt010 = await db.scalar(select(Agent).where(Agent.agent_code == "MKT-010"))
                camp = Campaign(
                    tenant_id="rks-global-internal",
                    name="Global Fabric Launch Campaign",
                    channel="linkedin",
                    status="pending_approval",
                    budget_inr=1500.0,
                    content_draft="How RKS accelerates Microsoft Fabric migrations.",
                )
                db.add(camp)
                pub_app = await create_approval_request(
                    db=db,
                    tenant_id="rks-global-internal",
                    requesting_agent=mkt010,
                    requested_action="Publish LinkedIn Thought Leadership Post",
                    action_category="social_publish",
                    business_reason="Scenario D marketing campaign",
                    supporting_data={"channel": "linkedin"},
                )
                await db.commit()
                pub_app_id = pub_app.id
            assert (await client.post(
                f"/api/v1/approvals/{pub_app_id}/decide",
                headers=headers,
                json={"decision": "approved", "comment": "Approved LinkedIn publish"},
            )).status_code == 200

            # SCENARIO E — Customer Support (Inquiry -> Classify -> KB RAG -> Draft -> HITL)
            await client.post(
                "/api/v1/knowledge/ingest",
                params={
                    "title": "Fabric Direct Lake Troubleshooting",
                    "content": "Direct Lake framing errors resolve by refreshing Lakehouse SQL endpoint metadata.",
                },
                headers=headers,
            )
            s_e = await client.post(
                "/api/v1/support/tickets",
                params={
                    "requester_name": "Elena Rostova",
                    "requester_contact": "elena@client.com",
                    "channel": "email",
                    "subject": "Fabric Direct Lake sync issue",
                    "description": "Metadata refresh needed on SQL endpoint",
                },
                headers=headers,
            )
            assert s_e.status_code == 200
            assert s_e.json()["status"] == "pending_approval"

            # SCENARIO F — Finance (GST Invoice Prep -> Human Verification -> Expense Tracking -> Dashboard)
            s_f = await client.post(
                "/api/v1/finance/invoices",
                params={"subtotal_inr": 250000.0, "gst_rate_pct": 18.0},
                headers=headers,
            )
            assert s_f.status_code == 200
            assert s_f.json()["total_inr"] == 295000.0
            assert (await client.post(
                f"/api/v1/approvals/{s_f.json()['approval_id']}/decide",
                headers=headers,
                json={"decision": "approved", "comment": "GST verified by H08/H01"},
            )).status_code == 200
            async with factory() as db:
                db.add(
                    Expense(
                        tenant_id="rks-global-internal",
                        billing_month=current_billing_month(),
                        category="aws_compute",
                        vendor_name="AWS",
                        description="EC2 compute",
                        amount_inr=11500.0,
                    )
                )
                await db.commit()

            # SCENARIO G — Management Daily Executive Summary & Live Dashboard Verification
            digest = await client.get("/api/v1/reports/executive-digest", headers=headers)
            assert digest.status_code == 200
            assert digest.json()["leads_total"] >= 1
            assert digest.json()["quotations_total"] >= 1

            dash = (await client.get("/api/v1/dashboard/executive", headers=headers)).json()
            assert dash["workforce"]["total_registered_agents"] == 100
            assert dash["revenue"]["leads_generated"] >= 1
            assert dash["operations"]["customer_tickets"] >= 1
            assert dash["budget"]["infrastructure_spending_inr"] >= 11500.0
