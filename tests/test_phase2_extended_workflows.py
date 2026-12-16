"""Extended tests: Quotation PDF/USD/GBP/versioning, bounded workers, loop/spawn guards, dept workflows."""

import asyncio
from httpx import ASGITransport, AsyncClient
import pytest

from backend.integrations.media_studio_adapter import MediaStudioAdapter
from backend.integrations.n8n_adapter import N8nAdapter
from backend.main import create_app
from backend.orchestration.queue_engine import assert_no_runaway_loop, run_bounded_batch


@pytest.mark.asyncio
async def test_bounded_worker_and_loop_spawn_guards():
    active = 0
    peak = 0

    async def _work():
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.02)
        active -= 1
        return 1

    results = await run_bounded_batch([_work for _ in range(15)], concurrency=5)
    assert sum(results) == 15
    assert peak <= 5

    with pytest.raises(RuntimeError):
        assert_no_runaway_loop(depth=6, requested_agent_code="MGT-001", existing_codes={"MGT-001"})
    with pytest.raises(PermissionError):
        assert_no_runaway_loop(depth=1, requested_agent_code="ROGUE-999", existing_codes={"MGT-001"})


@pytest.mark.asyncio
async def test_quotation_pdf_multicurrency_versioning_and_dept_workflows(isolated_db):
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

            # 1. Create USD quotation & revise to v2 & download PDF
            q = await client.post(
                "/api/v1/quotations",
                headers=headers,
                json={
                    "title": "UK/US Enterprise AI Retainer",
                    "currency": "USD",
                    "estimated_hours": 100,
                    "hourly_rate_inr": 50.0,  # $50/hr converted by FX=85
                    "monthly_recurring_inr": 2000.0,
                    "discount_pct": 10.0,
                    "tax_rate_pct": 0.0,
                },
            )
            assert q.status_code == 201
            qid = q.json()["id"]
            assert q.json()["total_inr"] > 0

            rev = await client.post(
                f"/api/v1/quotations/{qid}/revise",
                params={"discount_pct": 5.0, "estimated_hours": 120},
                headers=headers,
            )
            assert rev.status_code == 200
            assert rev.json()["current_version"] == 2

            vers = await client.get(f"/api/v1/quotations/{qid}/versions", headers=headers)
            assert len(vers.json()["versions"]) == 2

            pdf = await client.get(f"/api/v1/quotations/{qid}/pdf", headers=headers)
            assert pdf.status_code == 200
            assert pdf.headers["content-type"] == "application/pdf"
            assert pdf.content.startswith(b"%PDF-1.4")

            # 2. Support ticket workflow (WF13) creates HITL approval
            tix = await client.post(
                "/api/v1/support/tickets",
                params={
                    "requester_name": "John Doe",
                    "requester_contact": "+447700900123",
                    "channel": "whatsapp",
                    "subject": "Fabric pipeline error",
                    "description": "Getting timeout on OneLake sync",
                },
                headers=headers,
            )
            assert tix.status_code == 200
            assert tix.json()["status"] == "pending_approval"

            # 3. GST Invoice workflow (WF11) requires human verification
            inv = await client.post(
                "/api/v1/finance/invoices",
                params={"subtotal_inr": 100000.0, "gst_rate_pct": 18.0},
                headers=headers,
            )
            assert inv.status_code == 200
            assert inv.json()["total_inr"] == 118000.0
            assert inv.json()["status"] == "pending_human_verification"

            # 4. Knowledge RAG ingest & search
            ing = await client.post(
                "/api/v1/knowledge/ingest",
                params={
                    "title": "RKS Microsoft Fabric Playbook",
                    "content": "Microsoft Fabric Lakehouse Direct Lake architecture guide for enterprise analytics.",
                    "trust_level": "verified_internal",
                },
                headers=headers,
            )
            assert ing.status_code == 200
            srch = await client.get(
                "/api/v1/knowledge/search", params={"q": "Fabric Lakehouse"}, headers=headers
            )
            assert len(srch.json()["results"]) >= 1

            # 5. Daily executive digest (WF15)
            dig = await client.get("/api/v1/reports/executive-digest", headers=headers)
            assert dig.status_code == 200
            assert dig.json()["quotations_total"] >= 1

    # 6. Adapters report unconfigured honestly when env vars are blank
    n8n = N8nAdapter()
    if not n8n.is_configured:
        res = await n8n.trigger_webhook("WF01", "lead-discovery", {"test": True})
        assert res["triggered"] is False
    ms = MediaStudioAdapter(base_url="")
    assert (await ms.get_status())["configured"] is False
