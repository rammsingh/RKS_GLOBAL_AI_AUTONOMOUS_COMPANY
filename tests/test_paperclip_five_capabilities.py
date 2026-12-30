"""End-to-end verification of all 5 Paperclip Capabilities integrated into RKS AI Automation OS."""

from httpx import ASGITransport, AsyncClient
import pytest

from backend.main import create_app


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
async def test_all_five_paperclip_capabilities_end_to_end(isolated_db):
    app = create_app()
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            h01 = await _bootstrap_and_login(client)

            # Create a Sales Manager H03 employee for RBAC & privacy tests
            assert (
                await client.post(
                    "/api/v1/auth/users",
                    json={
                        "email": "sales@rksglobalai.com",
                        "full_name": "Sales Lead",
                        "password": "SalesPassword#2026",
                        "seat_codes": ["H03"],
                    },
                    headers=h01,
                )
            ).status_code == 201
            sales_login = await client.post(
                "/api/v1/auth/login",
                json={"email": "sales@rksglobalai.com", "password": "SalesPassword#2026"},
            )
            h03 = {"Authorization": f"Bearer {sales_login.json()['access_token']}"}

            # ------------------------------------------------------------------
            # 1. Atomic Task Checkout & Coalesced Wakeups (+ Capability 5 Privacy)
            # ------------------------------------------------------------------
            w1 = await client.post(
                "/api/v1/paperclip/wakeups/coalesce",
                json={
                    "agent_code": "MGT-006",
                    "coalesce_key": "opc-board-brief",
                    "objective": "Prepare confidential Founder OPC briefing",
                    "is_private": True,
                    "allowed_seat_codes": ["H01"],
                },
                headers=h01,
            )
            assert w1.status_code == 200 and w1.json()["coalesced"] is False
            task_id = w1.json()["task_id"]

            # Second rapid wakeup with same key coalesces cleanly
            w2 = await client.post(
                "/api/v1/paperclip/wakeups/coalesce",
                json={
                    "agent_code": "MGT-006",
                    "coalesce_key": "opc-board-brief",
                    "objective": "Duplicate rapid trigger",
                },
                headers=h01,
            )
            assert w2.status_code == 200 and w2.json()["coalesced"] is True
            assert w2.json()["task_id"] == task_id

            # Privacy check: H01 sees private task; H03 does NOT
            h01_tasks = (await client.get("/api/v1/tasks", headers=h01)).json()["tasks"]
            h03_tasks = (await client.get("/api/v1/tasks", headers=h03)).json()["tasks"]
            assert any(t["id"] == task_id for t in h01_tasks)
            assert all(t["id"] != task_id for t in h03_tasks)

            # Atomic checkout conflict guard
            c1 = await client.post(
                f"/api/v1/paperclip/tasks/{task_id}/checkout",
                json={"worker_id": "worker-alpha", "ttl_seconds": 120},
                headers=h01,
            )
            assert c1.status_code == 200
            run_token = c1.json()["checkout_run_id"]

            c2 = await client.post(
                f"/api/v1/paperclip/tasks/{task_id}/checkout",
                json={"worker_id": "worker-beta", "ttl_seconds": 120},
                headers=h01,
            )
            assert c2.status_code == 409

            # Wrong release token rejected (403); genuine token releases cleanly
            assert (
                await client.post(
                    f"/api/v1/paperclip/tasks/{task_id}/release",
                    json={"checkout_run_id": "wrong-token", "final_status": "completed"},
                    headers=h01,
                )
            ).status_code == 403
            assert (
                await client.post(
                    f"/api/v1/paperclip/tasks/{task_id}/release",
                    json={"checkout_run_id": run_token, "final_status": "completed"},
                    headers=h01,
                )
            ).status_code == 200

            # ------------------------------------------------------------------
            # 2. Agent & Skill Eval Kernel (Run, Blocked Promote, Pass Promote & Rollback)
            # ------------------------------------------------------------------
            suites = (await client.get("/api/v1/paperclip/evals/suites", headers=h01)).json()["suites"]
            assert len(suites) >= 3
            sal_suite = next(s for s in suites if s["code"] == "EVAL-SAL-011")

            er = await client.post(f"/api/v1/paperclip/evals/suites/{sal_suite['id']}/run", headers=h01)
            assert er.status_code == 200 and er.json()["passed"] is True

            # Bad instruction containing forbidden pattern 'AIza' is blocked from promotion (422)
            bad_promo = await client.post(
                "/api/v1/paperclip/evals/agents/SAL-011/promote",
                json={"new_instructions": "Proposal agent leaking key AIzaBadToken", "suite_id": sal_suite["id"]},
                headers=h01,
            )
            assert bad_promo.status_code == 422

            # Clean instruction passes Eval Kernel and promotes v1 -> v2
            good_promo = await client.post(
                "/api/v1/paperclip/evals/agents/SAL-011/promote",
                json={
                    "new_instructions": "Prepare accurate enterprise Proposal and obtain explicit human approval before dispatch.",
                    "suite_id": sal_suite["id"],
                },
                headers=h01,
            )
            assert good_promo.status_code == 200 and good_promo.json()["new_version"] == 2

            # Instant rollback v2 -> v1
            rb = await client.post(
                "/api/v1/paperclip/evals/agents/SAL-011/rollback",
                json={"target_version": 1},
                headers=h01,
            )
            assert rb.status_code == 200 and rb.json()["restored_version"] == 1

            # ------------------------------------------------------------------
            # 3. CLI Coding Harness & Isolated Worktree + Merge HITL Gate
            # ------------------------------------------------------------------
            j_git = await client.post(
                "/api/v1/paperclip/cli-harness/run",
                json={
                    "agent_code": "DEV-005",
                    "harness_type": "git_diff_review",
                    "branch_name": "feature/paperclip-qa",
                    "objective": "Verify isolated git log inspection",
                },
                headers=h01,
            )
            assert j_git.status_code == 201 and j_git.json()["status"] == "completed"
            j_id, j_app_id = j_git.json()["id"], j_git.json()["approval_id"]

            # Unapproved merge -> 403
            assert (
                await client.post(
                    f"/api/v1/paperclip/cli-harness/{j_id}/merge-approved?approval_id={j_app_id}",
                    headers=h01,
                )
            ).status_code == 403
            assert (
                await client.post(
                    f"/api/v1/approvals/{j_app_id}/decide",
                    json={"decision": "approved", "comment": "Code review clean"},
                    headers=h01,
                )
            ).status_code == 200
            m_ok = await client.post(
                f"/api/v1/paperclip/cli-harness/{j_id}/merge-approved?approval_id={j_app_id}",
                headers=h01,
            )
            assert m_ok.status_code == 200 and m_ok.json()["status"] == "merged_approved"

            # External binary absence handled honestly without failing
            j_cli = await client.post(
                "/api/v1/paperclip/cli-harness/run",
                json={"agent_code": "DEV-006", "harness_type": "claude_code", "branch_name": "feat/x", "objective": "Stage check"},
                headers=h01,
            )
            assert j_cli.status_code == 201

            # ------------------------------------------------------------------
            # 4. Interactive Agent Chat -> Mission Hand-off + Anchored Review
            # ------------------------------------------------------------------
            ch = await client.post(
                "/api/v1/paperclip/chats",
                json={"agent_code": "SAL-011", "title": "UK Fabric Expansion", "is_private": True},
                headers=h01,
            )
            assert ch.status_code == 201
            tid = ch.json()["id"]
            assert (await client.get(f"/api/v1/paperclip/chats/{tid}/messages", headers=h03)).status_code == 403

            msg = await client.post(
                f"/api/v1/paperclip/chats/{tid}/messages",
                json={"message": "Outline UK Microsoft Fabric proposal plan"},
                headers=h01,
            )
            assert msg.status_code == 200 and "SAL-011" in msg.json()["reply"]

            hoff = await client.post(f"/api/v1/paperclip/chats/{tid}/handoff", headers=h01)
            assert hoff.status_code == 200 and hoff.json()["mission_code"].startswith("MSN-")

            rv = await client.post(
                "/api/v1/paperclip/reviews",
                json={"target_type": "proposal", "target_id": "prop-1", "section_anchor": "pricing", "comment": "Clarify milestone hours"},
                headers=h01,
            )
            assert rv.status_code == 201
            assert (await client.post(f"/api/v1/paperclip/reviews/{rv.json()['id']}/resolve", headers=h01)).json()["status"] == "resolved"

            # ------------------------------------------------------------------
            # 5. Tool Gateway Runtime Enforcement ('off' blocks Mission execution)
            # ------------------------------------------------------------------
            assert (
                await client.put(
                    "/api/v1/paperclip/tool-gateway",
                    json={"agent_code": "*", "tool_name": "SKL-RESEARCH", "policy": "off", "notes": "Block external research temporarily"},
                    headers=h01,
                )
            ).status_code == 200

            blocked_msn = await client.post(
                "/api/v1/enterprise/missions",
                json={"objective": "Market research competitor pricing UK", "budget_inr": 20.0},
                headers=h01,
            )
            assert blocked_msn.status_code == 201
            # Every step in research mission checked SKL-RESEARCH and got escalated cleanly
            steps = (await client.get("/api/v1/enterprise/missions", headers=h01)).json()["missions"][0]["steps"]
            assert all(s["status"] == "escalated" for s in steps)
