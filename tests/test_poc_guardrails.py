"""Staging 5-agent POC allowlist, RBAC emergency stop, and HITL kill-switch enforcement tests."""

import pytest

POC_ALLOWED_AGENTS = {"MGT-001", "SAL-002", "SAL-006", "SAL-011", "FIN-002"}


@pytest.mark.asyncio
async def test_poc_kill_switch_and_hitl_gates(async_client, founder_headers, sales_headers):
    # 1. Verify all 100 agents remain registered, while ONLY the 5 POC agents are enabled/unpaused
    resp = await async_client.get("/api/v1/agents", headers=founder_headers)
    assert resp.status_code == 200
    payload = resp.json()
    assert payload.get("poc_allowlist_enabled") is True
    agents = payload if isinstance(payload, list) else (payload.get("agents") or payload.get("items", []))
    assert len(agents) == 100
    active_codes = {a["agent_code"] for a in agents if not a.get("is_paused", False)}
    assert active_codes == POC_ALLOWED_AGENTS, (
        f"Unexpected active agents outside POC scope: {active_codes ^ POC_ALLOWED_AGENTS}"
    )

    # Attempt to resume a non-POC agent while POC allowlist is enforced -> 403 Forbidden
    unpause_denied = await async_client.post(
        "/api/v1/agents/MKT-006/pause?paused=false",
        headers=founder_headers,
    )
    assert unpause_denied.status_code == 403

    # Create a qualified Sales-to-Quotation record & approve it BEFORE triggering kill-switch
    s2q = await async_client.post(
        "/api/v1/workflows/sales-to-quotation",
        headers=sales_headers,
        json={
            "company_name": "POC Verify Fabrics",
            "industry": "FinTech",
            "country": "India",
            "contact_name": "Amit Patel",
            "contact_email": "amit@pocfabrics.in",
        },
    )
    assert s2q.status_code == 200
    quotation_id = s2q.json()["quotation_id"]
    approval_id = s2q.json()["approval_id"]
    dec = await async_client.post(
        f"/api/v1/approvals/{approval_id}/decide",
        headers=founder_headers,
        json={"decision": "approved", "comment": "Approved prior to kill-switch drill"},
    )
    assert dec.status_code == 200

    # 2. Verify non-H01 seat (Sales H03) cannot trigger global emergency stop (403)
    bad_stop = await async_client.post(
        "/api/v1/system/emergency-stop",
        headers=sales_headers,
        json={"enabled": True, "reason": "Unauthorized test"},
    )
    assert bad_stop.status_code == 403

    # 3. Verify H01 emergency stop triggers cleanly and blocks even approved external dispatch,
    #    then cleanly revert emergency-stop inside try/finally inside the isolated test DB fixture.
    try:
        good_stop = await async_client.post(
            "/api/v1/system/emergency-stop",
            headers=founder_headers,
            json={"enabled": True, "reason": "POC kill-switch drill"},
        )
        assert good_stop.status_code == 200
        assert good_stop.json()["global_emergency_stop"] is True

        blocked_exec = await async_client.post(
            f"/api/v1/workflows/sales-to-quotation/{quotation_id}/execute-approved?approval_id={approval_id}",
            headers=founder_headers,
        )
        assert blocked_exec.status_code == 403

        # 4. Verify readiness endpoint remains responsive during kill-switch
        ready = await async_client.get("/ready")
        assert ready.status_code == 200
    finally:
        revert_stop = await async_client.post(
            "/api/v1/system/emergency-stop",
            headers=founder_headers,
            json={"enabled": False, "reason": "Revert POC kill-switch drill"},
        )
        assert revert_stop.status_code == 200
        assert revert_stop.json()["global_emergency_stop"] is False


@pytest.mark.asyncio
async def test_poc_closed_loop_dry_run_and_standby_adapters(async_client, founder_headers, sales_headers):
    """End-to-end staging POC dry run: MGT-001 -> SAL-002 -> SAL-006 -> SAL-011 -> FIN-002 + HITL + Audit/Cost + Adapters."""
    from backend.core.database import get_session_factory
    from backend.models.business import BusinessLead
    from backend.routing.model_router import clear_router_cache

    clear_router_cache()

    # 1. Confirm strictly 5 POC agents active and 95 paused; support routing disabled by default -> 403
    agents_resp = await async_client.get("/api/v1/agents", headers=founder_headers)
    assert agents_resp.status_code == 200
    all_agents = agents_resp.json()["agents"]
    assert len(all_agents) == 100
    paused_agents = [a for a in all_agents if a["is_paused"]]
    active_agents = {a["agent_code"] for a in all_agents if not a["is_paused"]}
    assert len(paused_agents) == 95
    assert active_agents == POC_ALLOWED_AGENTS

    disabled_sup = await async_client.post(
        "/api/v1/support/tickets",
        params={
            "requester_name": "Test Client",
            "requester_contact": "client@example.com",
            "channel": "email",
            "subject": "Test ticket",
            "description": "Should be blocked when SUP-002 is paused",
        },
        headers=founder_headers,
    )
    assert disabled_sup.status_code == 403

    # 2. MGT-001 orchestrates objective using active POC agents only
    ceo_resp = await async_client.post(
        "/api/v1/ceo/objectives",
        headers=founder_headers,
        json={
            "objective": "Qualify Acme Cloud India for Microsoft Fabric proposal and quotation",
            "idempotency_key": "poc-dry-run-ceo-001",
            "execute_now": True,
        },
    )
    assert ceo_resp.status_code == 200
    assert ceo_resp.json()["status"] == "completed"
    assert len(ceo_resp.json()["child_task_ids"]) >= 1

    # 3. Lead (SAL-002) -> Qualification (SAL-006) -> Draft Proposal & Quotation (SAL-011)
    s2q = await async_client.post(
        "/api/v1/workflows/sales-to-quotation",
        headers=sales_headers,
        json={
            "company_name": "Acme Cloud India Pvt Ltd",
            "industry": "FinTech SaaS",
            "country": "India",
            "region_code": "IN",
            "currency": "INR",
            "contact_name": "Rohan Verma",
            "contact_email": "rohan@acmecloud.in",
            "service_code": "SVC-MS-FABRIC",
            "estimated_hours": 160,
            "monthly_retainer_inr": 150000.0,
        },
    )
    assert s2q.status_code == 200
    s2q_data = s2q.json()
    assert s2q_data["status"] == "waiting_approval"
    assert s2q_data["icp_score"] >= 70
    quotation_id = s2q_data["quotation_id"]
    quote_approval_id = s2q_data["approval_id"]

    leads = (await async_client.get("/api/v1/crm/leads", headers=founder_headers)).json()["leads"]
    assert any(l["company_name"] == "Acme Cloud India Pvt Ltd" and l["icp_score"] >= 70 for l in leads)

    proposals = (await async_client.get("/api/v1/proposals", headers=founder_headers)).json()["proposals"]
    assert any(p["id"] == s2q_data["proposal_id"] and p["status"] == "pending_approval" for p in proposals)

    pdf_res = await async_client.get(f"/api/v1/quotations/{quotation_id}/pdf", headers=founder_headers)
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-1.4")

    # Verify new niche service catalog lines & dynamic rate-card mapping (Training & Data Migration)
    cat = (await async_client.get("/api/v1/catalog", headers=founder_headers)).json()
    svc_codes = {s["code"] for s in cat["services"]}
    assert {"SVC-DATA-MIGRATION", "SVC-SAAS-PLATFORM", "SVC-AI-TRAINING"}.issubset(svc_codes)
    train_s2q = await async_client.post(
        "/api/v1/workflows/sales-to-quotation",
        headers=sales_headers,
        json={
            "company_name": "Bajaj IT Academy",
            "industry": "Enterprise IT Consulting",
            "country": "India",
            "contact_name": "Neha Kulkarni",
            "contact_email": "neha@bajajit.in",
            "service_code": "SVC-AI-TRAINING",
        },
    )
    assert train_s2q.status_code == 200
    assert train_s2q.json()["rate_card_code"] == "RC-AI-TRAINER"
    assert "Training" in train_s2q.json()["practice_area"]

    # 4. Draft GST Invoice (FIN-002) linked to quotation
    inv = await async_client.post(
        "/api/v1/finance/invoices",
        params={"subtotal_inr": 630000.0, "gst_rate_pct": 18.0, "quotation_id": quotation_id},
        headers=founder_headers,
    )
    assert inv.status_code == 200
    inv_data = inv.json()
    assert inv_data["status"] == "pending_human_verification"
    invoice_id = inv_data["invoice_id"]
    invoice_approval_id = inv_data["approval_id"]

    # 5. Enforce HITL Approval Gates (unapproved blocked; non-H01 cannot sign critical statutory filing)
    unapproved_quote_exec = await async_client.post(
        f"/api/v1/workflows/sales-to-quotation/{quotation_id}/execute-approved?approval_id={quote_approval_id}",
        headers=founder_headers,
    )
    assert unapproved_quote_exec.status_code == 403

    unapproved_inv_exec = await async_client.post(
        f"/api/v1/finance/invoices/{invoice_id}/verify-and-issue?approval_id={invoice_approval_id}",
        headers=founder_headers,
    )
    assert unapproved_inv_exec.status_code == 403

    sales_try_approve_gst = await async_client.post(
        f"/api/v1/approvals/{invoice_approval_id}/decide",
        headers=sales_headers,
        json={"decision": "approved", "comment": "Unauthorized seat test"},
    )
    assert sales_try_approve_gst.status_code == 403

    # Founder H01 approves quotation & statutory invoice issuance
    q_dec = await async_client.post(
        f"/api/v1/approvals/{quote_approval_id}/decide",
        headers=founder_headers,
        json={"decision": "approved", "comment": "POC quotation approved"},
    )
    assert q_dec.status_code == 200

    q_exec = await async_client.post(
        f"/api/v1/workflows/sales-to-quotation/{quotation_id}/execute-approved?approval_id={quote_approval_id}",
        headers=founder_headers,
    )
    assert q_exec.status_code == 200
    assert q_exec.json()["external_send_blocked"] is True  # SMTP unconfigured -> never simulates send

    i_dec = await async_client.post(
        f"/api/v1/approvals/{invoice_approval_id}/decide",
        headers=founder_headers,
        json={"decision": "approved", "comment": "POC GST invoice verified"},
    )
    assert i_dec.status_code == 200

    i_exec = await async_client.post(
        f"/api/v1/finance/invoices/{invoice_id}/verify-and-issue?approval_id={invoice_approval_id}",
        headers=founder_headers,
    )
    assert i_exec.status_code == 200
    assert i_exec.json()["status"] == "issued"

    # 6. Audit Log & Cost Ledger Verification
    audit_actions = {
        entry["action"]
        for entry in (await async_client.get("/api/v1/audit/logs", headers=founder_headers)).json()["logs"]
    }
    assert "ceo_objective_orchestrated" in audit_actions
    assert "approval_requested" in audit_actions
    assert "approval_approved" in audit_actions
    assert "approved_quotation_outreach_executed" in audit_actions
    assert "invoice_draft_prepared" in audit_actions
    assert "invoice_verified_and_issued" in audit_actions

    ledger_entries = (await async_client.get("/api/v1/budget/ledger", headers=founder_headers)).json()["entries"]
    assert len(ledger_entries) >= 1
    assert any(e["status"] == "settled" for e in ledger_entries)

    # 7. Tenant isolation check
    factory = get_session_factory()
    async with factory() as db:
        db.add(BusinessLead(tenant_id="other-isolated-tenant", company_name="Cross Tenant Rival Ltd"))
        await db.commit()
    scoped_leads = (await async_client.get("/api/v1/crm/leads", headers=founder_headers)).json()["leads"]
    assert all(l["company_name"] != "Cross Tenant Rival Ltd" for l in scoped_leads)

    # 8. Unconfigured external adapters report honest standby/unconfigured/degraded status
    for adapter_code, expected_status in [
        ("n8n", "standby"),
        ("rks_media_studio", "standby"),
        ("whatsapp_business", "unconfigured"),
        ("email_smtp", "unconfigured"),
        ("aws_s3", "unconfigured"),
    ]:
        probe = await async_client.post(f"/api/v1/integrations/{adapter_code}/health", headers=founder_headers)
        assert probe.status_code == 200
        body = probe.json()
        assert body["health_status"] == expected_status
        assert body["external_send_blocked"] is True


@pytest.mark.asyncio
async def test_poc_optional_support_routing_and_configurable_budget_alerts(tmp_path):
    """Verify optional SUP-002 activation and ENV/Secrets configurable budget (spend alerts + kill-switch, non-freeze)."""
    import os
    from httpx import ASGITransport, AsyncClient
    from sqlalchemy import select
    from backend.budgeting.service import BudgetExceededError, get_budget_status, reserve_budget
    from backend.core.config import get_settings
    from backend.core.database import Base, get_engine, get_session_factory, reset_engine
    from backend.main import create_app
    from backend.models.governance import AuditLog, Incident, Notification

    env_keys = [
        "DATABASE_URL",
        "SYNC_DATABASE_URL",
        "POC_ALLOWLIST_ENABLED",
        "POC_ENABLE_SUPPORT_ROUTING",
        "MONTHLY_BUDGET_HARD_LIMIT_INR",
        "MONTHLY_AI_API_LIMIT_INR",
        "BUDGET_ALLOW_LIMIT_OVERRIDE",
        "BUDGET_HARD_FREEZE_ENABLED",
    ]
    prev_env = {k: os.environ.get(k) for k in env_keys}
    db_file = tmp_path / "test_poc_sup_budget.db"
    try:
        os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_file.as_posix()}"
        os.environ["SYNC_DATABASE_URL"] = f"sqlite:///{db_file.as_posix()}"
        os.environ["POC_ALLOWLIST_ENABLED"] = "true"
        os.environ["POC_ENABLE_SUPPORT_ROUTING"] = "true"
        os.environ["MONTHLY_BUDGET_HARD_LIMIT_INR"] = "12000"
        os.environ["MONTHLY_AI_API_LIMIT_INR"] = "6000"
        os.environ["BUDGET_ALLOW_LIMIT_OVERRIDE"] = "true"
        os.environ["BUDGET_HARD_FREEZE_ENABLED"] = "false"
        get_settings.cache_clear()
        await reset_engine()

        engine = get_engine()
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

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

                # Optional SUP-002 included -> exactly 6 active agents, 94 paused
                agents_resp = await client.get("/api/v1/agents", headers=h01)
                active_codes = {a["agent_code"] for a in agents_resp.json()["agents"] if not a["is_paused"]}
                assert active_codes == POC_ALLOWED_AGENTS | {"SUP-002"}

                # Support ticket routes via SUP-002 with HITL gate
                sup = await client.post(
                    "/api/v1/support/tickets",
                    params={
                        "requester_name": "Staging Pilot User",
                        "requester_contact": "pilot@client.in",
                        "channel": "email",
                        "subject": "Fabric API Onboarding Help",
                        "description": "Need assistance connecting workspace",
                    },
                    headers=h01,
                )
                assert sup.status_code == 200
                assert sup.json()["assigned_agent_code"] == "SUP-002"
                assert sup.json()["status"] == "pending_approval"

                # ENV budget config verified (12,000 hard limit, 6,000 AI API limit, hard_freeze disabled)
                b_stat = (await client.get("/api/v1/budget/status", headers=h01)).json()
                assert b_stat["hard_limit_inr"] == 12000.0
                assert b_stat["ai_api_limit_inr"] == 6000.0
                assert b_stat["hard_freeze_enabled"] is False

                # Exceeding 12,000 emits Spend Alert + Incident + AuditLog instead of unchangeable hard freeze
                factory = get_session_factory()
                async with factory() as db:
                    await reserve_budget(db, "rks-global-internal", 12500.0, category="aws_infra")
                    await db.commit()
                    snap = await get_budget_status(db, "rks-global-internal")
                    assert snap.tier == "limit_alert_exceeded"
                    alerts = (await db.scalars(select(Notification).where(Notification.seat_code == "H01"))).all()
                    assert any("Spend Alert" in n.title for n in alerts)
                    inc = await db.scalar(select(Incident).where(Incident.category == "budget_spend_alert"))
                    assert inc is not None
                    audit = await db.scalar(select(AuditLog).where(AuditLog.action == "budget_spend_alert"))
                    assert audit is not None

                # Kill-switch halts execution immediately when H01 triggers emergency-stop, then cleanly reverts
                try:
                    stop = await client.post(
                        "/api/v1/system/emergency-stop",
                        headers=h01,
                        json={"enabled": True, "reason": "Verify kill-switch in alert mode"},
                    )
                    assert stop.status_code == 200
                    async with factory() as db:
                        with pytest.raises(BudgetExceededError):
                            await reserve_budget(db, "rks-global-internal", 100.0, category="ai_api")
                finally:
                    rev = await client.post(
                        "/api/v1/system/emergency-stop",
                        headers=h01,
                        json={"enabled": False, "reason": "Revert kill-switch after drill"},
                    )
                    assert rev.status_code == 200
    finally:
        for k, v in prev_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        await reset_engine()
        get_settings.cache_clear()
