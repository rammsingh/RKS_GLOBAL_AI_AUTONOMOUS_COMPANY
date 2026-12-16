"""Tests for croniter scheduler, event bus, system health, onboarding, marketing, and HR workflows."""

from httpx import ASGITransport, AsyncClient
import pytest

from backend.main import create_app


@pytest.mark.asyncio
async def test_scheduler_events_and_all_remaining_workflows(isolated_db):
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

            # 1. Croniter Scheduler Tick (enqueues Wave-1 scheduled MGT/SAL jobs)
            sched = await client.post("/api/v1/scheduler/tick", headers=headers)
            assert sched.status_code == 200
            assert sched.json()["checked_schedules"] >= 1
            assert len(sched.json()["enqueued_agents"]) >= 1

            # 2. Event Bus Dispatch (event_triggered agents SAL-006 & SAL-007)
            evt = await client.post(
                "/api/v1/events/emit",
                params={"event_name": "lead_discovered"},
                json={"company": "Acme Global"},
                headers=headers,
            )
            assert evt.status_code == 200
            assert len(evt.json()["triggered"]) == 2

            # 3. System Health Snapshot
            health = await client.get("/api/v1/system/health", headers=headers)
            assert health.status_code == 200
            assert health.json()["database"] == "connected"
            assert health.json()["queue"]["mode"] == "db_queue_fallback"
            assert health.json()["queue_depth"] >= 1

            # 4. Client Onboarding Workflow (#4)
            onb = await client.post(
                "/api/v1/workflows/client-onboarding",
                params={
                    "company_name": "Nova Bank UK",
                    "primary_contact": "Sarah Lee",
                    "billing_email": "sarah@novabank.co.uk",
                    "country": "UK",
                },
                headers=headers,
            )
            assert onb.status_code == 200
            assert onb.json()["status"] == "onboarding_pending_welcome_approval"
            assert len((await client.get("/api/v1/customers", headers=headers)).json()["customers"]) == 1

            # 5. Project Creation (#5)
            proj = await client.post(
                "/api/v1/projects",
                params={"name": "OneLake Migration", "department_code": "DAT", "scope_summary": "Fabric lakehouse"},
                headers=headers,
            )
            assert proj.status_code == 200
            assert len((await client.get("/api/v1/projects", headers=headers)).json()["projects"]) >= 2

            # 6. Marketing Content Workflow (#7)
            mkt = await client.post(
                "/api/v1/workflows/marketing-content",
                params={"campaign_name": "Q1 AI Automation", "channel": "linkedin", "topic": "Autonomous Ops"},
                headers=headers,
            )
            assert mkt.status_code == 200
            assert mkt.json()["status"] == "pending_approval"
            assert len((await client.get("/api/v1/campaigns", headers=headers)).json()["campaigns"]) == 1

            # 7. HR Recruitment & Untrusted Resume Screening Workflow (#9)
            hr = await client.post(
                "/api/v1/workflows/recruitment",
                params={
                    "job_title": "Lead AI Engineer",
                    "department_code": "DEV",
                    "candidate_name": "Arjun Verma",
                    "candidate_email": "arjun@example.com",
                    "resume_text": "8 years Python, FastAPI, LangGraph, AWS, SQL, AI agents.",
                },
                headers=headers,
            )
            assert hr.status_code == 200
            assert hr.json()["score"] >= 70
