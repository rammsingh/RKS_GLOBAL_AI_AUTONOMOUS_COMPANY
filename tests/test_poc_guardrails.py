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
