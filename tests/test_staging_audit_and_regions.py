"""Tests for AWS Staging readiness audit: fail-closed config, honest integrations, Hiring-to-Onboarding HITL, and India/UAE/US commercial profiles."""

from httpx import ASGITransport, AsyncClient
import pytest

from backend.core.config import Settings
from backend.integrations.adapters import assert_external_channel_ready
from backend.main import create_app


def test_fail_closed_settings_invariants_and_unconfigured_send_blocks():
    # worker_concurrency strictly bounded 1..25
    with pytest.raises(ValueError):
        Settings(worker_concurrency=0)
    with pytest.raises(ValueError):
        Settings(worker_concurrency=26)

    # Monthly hard cap cannot exceed INR 50,000
    with pytest.raises(ValueError):
        Settings(monthly_budget_hard_limit_inr=60000.0)

    # Budget ladder inversion blocked
    with pytest.raises(ValueError):
        Settings(budget_warning_inr=40000.0, budget_review_inr=30000.0)

    # Production mode blocks placeholder secrets & wildcard CORS
    with pytest.raises(ValueError):
        Settings(app_env="production")
    with pytest.raises(ValueError):
        Settings(
            app_env="production",
            jwt_secret_key="x" * 40,
            csrf_secret_key="y" * 32,
            cors_origins="*",
        )

    # Unconfigured external channels fail closed instead of simulating external sends
    with pytest.raises(PermissionError):
        assert_external_channel_ready("email_smtp")
    with pytest.raises(PermissionError):
        assert_external_channel_ready("whatsapp_business")
    with pytest.raises(PermissionError):
        assert_external_channel_ready("n8n")


@pytest.mark.asyncio
async def test_hiring_scorecard_panel_offer_onboarding_and_region_commercials(isolated_db):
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
            h01 = {"Authorization": f"Bearer {login.json()['access_token']}"}

            # 1. Honest integration standby/unconfigured checks
            n8n_probe = await client.post("/api/v1/integrations/n8n/health", headers=h01)
            assert n8n_probe.status_code == 200
            assert n8n_probe.json()["health_status"] == "standby"
            assert n8n_probe.json()["external_send_blocked"] is True

            # 2. Hiring -> Interview Scorecard -> Human Panel Decision -> Versioned Offer -> Onboarding
            scr = await client.post(
                "/api/v1/workflows/recruitment",
                params={
                    "job_title": "Fabric Data Engineer",
                    "department_code": "DAT",
                    "candidate_name": "Kavita Deshmukh",
                    "candidate_email": "kavita.fabric@example.com",
                    "resume_text": "Python, Microsoft Fabric, Power BI, SQL, FastAPI, AI pipelines",
                },
                headers=h01,
            )
            assert scr.status_code == 200
            cand_id = scr.json()["candidate_id"]

            card = await client.post(
                f"/api/v1/adm/hiring/{cand_id}/scorecard",
                headers=h01,
                json={
                    "technical_score": 88,
                    "communication_score": 84,
                    "ai_leverage_score": 90,
                    "recommended_role": "specialist",
                    "recommended_department": "DAT",
                    "recommended_ctc_inr": 900000.0,
                    "interviewer_notes": "Strong Fabric + DAX + FastAPI hands-on evaluation.",
                },
            )
            assert card.status_code == 201
            panel_app_id = card.json()["panel_approval_id"]
            assert card.json()["stage"] == "interview_evaluated"

            # Unapproved panel decision MUST be rejected (403)
            pre_panel = await client.post(
                f"/api/v1/adm/hiring/{cand_id}/panel-decision",
                headers=h01,
                json={
                    "approval_id": panel_app_id,
                    "decision": "hire",
                    "designation": "Microsoft Fabric Engineer",
                    "annual_ctc_inr": 900000.0,
                    "joining_date": "2027-02-15",
                },
            )
            assert pre_panel.status_code == 403

            # Approve panel decision via HITL -> create draft versioned offer
            dec = await client.post(
                f"/api/v1/approvals/{panel_app_id}/decide",
                headers=h01,
                json={"decision": "approved", "comment": "Panel approved hire"},
            )
            assert dec.status_code == 200

            panel_exec = await client.post(
                f"/api/v1/adm/hiring/{cand_id}/panel-decision",
                headers=h01,
                json={
                    "approval_id": panel_app_id,
                    "decision": "hire",
                    "designation": "Microsoft Fabric Engineer",
                    "annual_ctc_inr": 900000.0,
                    "joining_date": "2027-02-15",
                },
            )
            assert panel_exec.status_code == 200
            offer_id = panel_exec.json()["offer_letter_id"]
            offer_app_id = panel_exec.json()["offer_approval_id"]
            assert offer_id is not None and offer_app_id is not None

            # Cannot onboard BEFORE offer letter HITL approval & issuance
            pre_onboard = await client.post(
                f"/api/v1/adm/offer-letters/{offer_id}/onboard",
                headers=h01,
                json={
                    "username": "kavita.dat",
                    "temporary_password": "KavitaInitPw#2027",
                    "org_role": "specialist",
                    "department_code": "DAT",
                },
            )
            assert pre_onboard.status_code == 403

            # Approve & issue offer -> onboard into multi-user login
            await client.post(
                f"/api/v1/approvals/{offer_app_id}/decide",
                headers=h01,
                json={"decision": "approved", "comment": "Offer CTC signed off"},
            )
            iss = await client.post(
                f"/api/v1/adm/offer-letters/{offer_id}/issue?approval_id={offer_app_id}",
                headers=h01,
            )
            assert iss.status_code == 200
            assert iss.json()["status"] == "issued"

            onboard = await client.post(
                f"/api/v1/adm/offer-letters/{offer_id}/onboard",
                headers=h01,
                json={
                    "username": "kavita.dat",
                    "temporary_password": "KavitaInitPw#2027",
                    "org_role": "specialist",
                    "department_code": "DAT",
                    "experience_band": "2 yr",
                    "seat_codes": [],
                },
            )
            assert onboard.status_code == 201
            assert onboard.json()["username"] == "kavita.dat"
            assert onboard.json()["default_module"] == "databi"
            assert onboard.json()["must_reset_password"] is True

            # Verify onboarded employee can log in with User ID
            k_login = await client.post(
                "/api/v1/auth/login",
                json={"identifier": "kavita.dat", "password": "KavitaInitPw#2027"},
            )
            assert k_login.status_code == 200
            assert k_login.json()["user"]["must_reset_password"] is True

            # 3. Region-Aware Commercial Profiles (India, UAE, US) + PDF + Outreach Cap
            rp = await client.get("/api/v1/catalog/region-profiles", headers=h01)
            assert rp.status_code == 200
            codes = {p["region_code"] for p in rp.json()["profiles"]}
            assert codes == {"IN", "AE", "US"}

            uae_s2q = await client.post(
                "/api/v1/workflows/sales-to-quotation",
                headers=h01,
                json={
                    "company_name": "Emirates Cloud Logistics",
                    "industry": "Logistics Tech",
                    "country": "UAE",
                    "region_code": "AE",
                    "currency": "AED",
                    "tax_id_ref": "TRN-100294857300003",
                    "contact_name": "Tariq Al Mansoor",
                    "contact_email": "tariq@emiratescloud.ae",
                    "service_code": "SVC-MS-FABRIC",
                },
            )
            assert uae_s2q.status_code == 200
            u_data = uae_s2q.json()
            assert u_data["region_profile"]["region_code"] == "AE"
            assert u_data["region_profile"]["currency"] == "AED"
            assert u_data["region_profile"]["tax_rate_pct"] == 5.0
            assert u_data["region_profile"]["tax_id_ref"] == "TRN-100294857300003"

            pdf_res = await client.get(f"/api/v1/quotations/{u_data['quotation_id']}/pdf", headers=h01)
            assert pdf_res.status_code == 200
            assert pdf_res.content.startswith(b"%PDF-1.4")

            us_s2q = await client.post(
                "/api/v1/workflows/sales-to-quotation",
                headers=h01,
                json={
                    "company_name": "Hudson Analytics Inc.",
                    "industry": "SaaS",
                    "country": "USA",
                    "region_code": "US",
                    "currency": "USD",
                    "tax_id_ref": "MSA-2027-US-01 / W-8BEN-E",
                    "contact_name": "Elena Vance",
                    "contact_email": "elena@hudsonanalytics.com",
                },
            )
            assert us_s2q.status_code == 200
            assert us_s2q.json()["region_profile"]["region_code"] == "US"
            assert us_s2q.json()["region_profile"]["currency"] == "USD"
            assert us_s2q.json()["region_profile"]["tax_rate_pct"] == 0.0

            mkt_us = await client.post(
                "/api/v1/workflows/marketing-content",
                params={
                    "campaign_name": "US Fabric Modernization Q1",
                    "channel": "linkedin",
                    "topic": "Microsoft Fabric Migration for US SaaS CTOs",
                    "region_code": "US",
                },
                headers=h01,
            )
            assert mkt_us.status_code == 200
            assert mkt_us.json()["region_routing"]["region_code"] == "US"
            assert mkt_us.json()["region_routing"]["daily_hitl_outreach_cap"] == 20
