"""Integration & security tests for Module 25: Admin, HR & Corporate Affairs (ADM)."""

from httpx import ASGITransport, AsyncClient
import pytest

from backend.main import create_app


@pytest.mark.asyncio
async def test_adm_admin_hr_module_end_to_end(isolated_db):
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
            h01 = {"Authorization": f"Bearer {login.json()['access_token']}"}

            # Create non-HR Sales user (H03) to verify RBAC boundaries on GST & Offer Letters
            await client.post(
                "/api/v1/auth/users",
                headers=h01,
                json={
                    "email": "sales@rksglobalai.com",
                    "full_name": "Sales Rep",
                    "password": "SalesPassword#2026",
                    "seat_codes": ["H03"],
                },
            )
            s_login = await client.post(
                "/api/v1/auth/login",
                json={"email": "sales@rksglobalai.com", "password": "SalesPassword#2026"},
            )
            h03 = {"Authorization": f"Bearer {s_login.json()['access_token']}"}

            # Verify agent workforce stayed strictly at 100
            assert (await client.get("/api/v1/agents", headers=h01)).json()["total"] == 100

            # A. Company Introduction Writer: create, edit v2, export .md
            prof = await client.post(
                "/api/v1/adm/company-profiles",
                headers=h01,
                json={"profile_type": "detailed", "title": "RKS Enterprise Capability Deck", "custom_focus": "Microsoft Fabric"},
            )
            assert prof.status_code == 201
            pid = prof.json()["id"]
            assert "RKS Global AI Consulting Pvt. Ltd." in prof.json()["content"]

            upd = await client.put(
                f"/api/v1/adm/company-profiles/{pid}",
                headers=h01,
                json={"content": "Updated verified RKS Global AI capability statement."},
            )
            assert upd.status_code == 200
            assert upd.json()["version"] == 2

            exp = await client.get(f"/api/v1/adm/company-profiles/{pid}/export", headers=h01)
            assert exp.status_code == 200
            assert b"Updated verified RKS Global AI" in exp.content

            # B. GST Return Filing Reminder: schedule, escalate overdue, block H03, verify via H01
            gst = await client.post(
                "/api/v1/adm/gst-reminders",
                headers=h01,
                json={"return_type": "GSTR-9", "filing_period": "2025-12", "due_date": "2025-12-31T18:00:00Z"},
            )
            assert gst.status_code == 201
            gid = gst.json()["id"]

            esc = await client.post("/api/v1/adm/gst-reminders/check-escalations", headers=h01)
            assert esc.status_code == 200
            assert gid in esc.json()["newly_escalated"]

            assert (
                await client.post(
                    f"/api/v1/adm/gst-reminders/{gid}/verify-filed",
                    headers=h03,
                    json={"supporting_doc_ref": "ARN-FAKE"},
                )
            ).status_code == 403
            ver = await client.post(
                f"/api/v1/adm/gst-reminders/{gid}/verify-filed",
                headers=h01,
                json={"supporting_doc_ref": "ARN-2026-998877"},
            )
            assert ver.status_code == 200
            assert ver.json()["status"] == "verified_filed"

            # C. WhatsApp Response Writer (English-only & Regional Tone + HITL Gate)
            wa = await client.post(
                "/api/v1/adm/whatsapp",
                headers=h01,
                json={
                    "name": "Partner Greeting",
                    "audience": "partner",
                    "language": "hi",
                    "tone": "polite",
                    "context": "Thank you for yesterday's strategy meeting",
                },
            )
            assert wa.status_code == 201
            wid = wa.json()["id"]
            w_app_id = wa.json()["approval_id"]
            assert "Namaste from RKS Global AI Consulting Pvt. Ltd." in wa.json()["template_body"]

            assert (
                await client.post(f"/api/v1/adm/whatsapp/{wid}/execute-send", params={"approval_id": w_app_id}, headers=h01)
            ).status_code == 403
            await client.post(
                f"/api/v1/approvals/{w_app_id}/decide",
                headers=h01,
                json={"decision": "approved", "comment": "Approved Hindi WA reply"},
            )
            assert (
                await client.post(f"/api/v1/adm/whatsapp/{wid}/execute-send", params={"approval_id": w_app_id}, headers=h01)
            ).status_code == 200

            # D. Sales Intern Job Description (Reuses job_openings + HITL Gate)
            jd = await client.post(
                "/api/v1/adm/job-descriptions",
                headers=h01,
                json={"title": "Sales Intern", "department_code": "SAL"},
            )
            assert jd.status_code == 201
            jid = jd.json()["id"]
            jd_app_id = jd.json()["approval_id"]
            assert (await client.post(f"/api/v1/adm/job-descriptions/{jid}/publish", params={"approval_id": jd_app_id}, headers=h01)).status_code == 403
            await client.post(f"/api/v1/approvals/{jd_app_id}/decide", headers=h01, json={"decision": "approved"})
            pub = await client.post(f"/api/v1/adm/job-descriptions/{jid}/publish", params={"approval_id": jd_app_id}, headers=h01)
            assert pub.json()["status"] == "published"

            # E. Offer Letter Management (Restricted H01/H10 + Versioned + HITL Gate)
            assert (await client.get("/api/v1/adm/offer-letters", headers=h03)).status_code == 403
            off = await client.post(
                "/api/v1/adm/offer-letters",
                headers=h01,
                json={
                    "candidate_name": "Rohan Kapoor",
                    "candidate_email": "rohan@example.com",
                    "designation": "Sales Intern",
                    "annual_ctc_inr": 240000.0,
                    "joining_date": "2027-01-10",
                },
            )
            assert off.status_code == 201
            oid = off.json()["id"]
            rev = await client.post(
                f"/api/v1/adm/offer-letters/{oid}/revise",
                headers=h01,
                json={"annual_ctc_inr": 300000.0},
            )
            assert rev.status_code == 200
            assert rev.json()["version"] == 2
            rev_app_id = rev.json()["approval_id"]
            assert (await client.post(f"/api/v1/adm/offer-letters/{oid}/issue", params={"approval_id": rev_app_id}, headers=h01)).status_code == 403
            await client.post(f"/api/v1/approvals/{rev_app_id}/decide", headers=h01, json={"decision": "approved"})
            iss = await client.post(f"/api/v1/adm/offer-letters/{oid}/issue", params={"approval_id": rev_app_id}, headers=h01)
            assert iss.json()["status"] == "issued"

            # F. Extensible Task Registry ("Show More" discovery + custom add)
            tasks = (await client.get("/api/v1/adm/tasks", headers=h01)).json()["tasks"]
            assert any(t["code"] == "ADM-06-SHOW-MORE-DISCOVERY" and t["status"] == "pending_discovery" for t in tasks)
            custom = await client.post(
                "/api/v1/adm/tasks",
                headers=h01,
                json={"code": "ADM-07-NDA", "title": "Mutual NDA Generator", "assigned_agent_code": "OPS-004"},
            )
            assert custom.status_code == 201

            # Overview live counts
            ov = (await client.get("/api/v1/adm/overview", headers=h01)).json()
            assert ov["profiles_count"] >= 1
            assert ov["offer_letters_count"] >= 1
