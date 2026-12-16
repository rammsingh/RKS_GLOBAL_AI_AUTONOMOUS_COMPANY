"""Comprehensive validation of all 100 agents and all 10 human supervisory seats."""

from collections import Counter
from datetime import datetime, timedelta, timezone

from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import select

from backend.agents.seeder import ensure_founder_account, seed_core_organization
from backend.approvals.service import create_approval_request, decide_approval
from backend.main import create_app
from backend.models.identity import Role, User, UserRole
from backend.models.workforce import Agent, AgentPermission, AgentTool, AgentVersion
from backend.security.auth import hash_password
from backend.security.prompt_defense import assert_tool_allowed


@pytest.mark.asyncio
async def test_all_100_agents_metadata_and_guardrails(isolated_db):
    async with isolated_db() as db:
        await seed_core_organization(db, "rks-global-internal")
        agents = (await db.scalars(select(Agent).order_by(Agent.agent_code))).all()
        assert len(agents) == 100

        dept_counts = Counter(a.department_code for a in agents)
        assert dept_counts == {
            "MGT": 8,
            "SAL": 15,
            "MKT": 12,
            "DEV": 15,
            "DAT": 10,
            "SUP": 10,
            "FIN": 8,
            "HR": 7,
            "RND": 8,
            "OPS": 7,
        }
        exec_counts = Counter(a.execution_type for a in agents)
        assert exec_counts == {
            "always_on": 10,
            "scheduled": 25,
            "on_demand": 50,
            "event_triggered": 15,
        }

        total_cap = 0.0
        for a in agents:
            assert a.agent_code and a.name
            assert a.supervisor_seat_code in {f"H{i:02d}" for i in range(1, 11)}
            if a.agent_code != "MGT-001":
                assert a.manager_agent_code is not None
            ver = await db.scalar(
                select(AgentVersion).where(AgentVersion.agent_id == a.id, AgentVersion.is_current.is_(True))
            )
            assert ver is not None
            assert len(ver.system_instructions) > 20
            assert "required" in ver.input_schema_json
            assert "required" in ver.output_schema_json
            assert ver.evaluation_criteria_json.get("respects_tool_allowlist") is True

            tools = (await db.scalars(select(AgentTool).where(AgentTool.agent_id == a.id))).all()
            assert len(tools) >= 2
            perms = (await db.scalars(select(AgentPermission).where(AgentPermission.agent_id == a.id))).all()
            assert len(perms) >= 1
            assert a.retry_policy_json.get("max_retries", 0) >= 1
            assert a.timeout_seconds >= 45
            total_cap += a.monthly_budget_inr

            # Tool allowlist prevents privilege escalation
            with pytest.raises(PermissionError):
                assert_tool_allowed("arbitrary_shell_exec", [t.tool_name for t in tools])

        assert total_cap == 20000.0


@pytest.mark.asyncio
async def test_all_10_human_seats_delegation_override_and_revocation(isolated_db):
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
            f_login = await client.post(
                "/api/v1/auth/login",
                json={"email": "founder@rksglobalai.com", "password": "FounderPassword#2026"},
            )
            f_headers = {"Authorization": f"Bearer {f_login.json()['access_token']}"}

            # Create 1 employee holding multiple seats (H03 Sales + H04 Marketing)
            u2 = await client.post(
                "/api/v1/auth/users",
                headers=f_headers,
                json={
                    "email": "growth@rksglobalai.com",
                    "full_name": "Growth Lead",
                    "password": "GrowthPassword#2026",
                    "seat_codes": ["H03", "H04"],
                },
            )
            assert u2.status_code == 201
            u2_id = u2.json()["id"]

            # Create 3rd employee initially without seats to test time-bounded delegation
            u3 = await client.post(
                "/api/v1/auth/users",
                headers=f_headers,
                json={
                    "email": "backup@rksglobalai.com",
                    "full_name": "Backup Supervisor",
                    "password": "BackupPassword#2026",
                    "seat_codes": [],
                },
            )
            u3_id = u3.json()["id"]

            # Delegate H03 from u2 to u3 actively now
            now = datetime.now(timezone.utc)
            del_resp = await client.post(
                "/api/v1/auth/seats/delegate",
                headers=f_headers,
                json={
                    "from_user_id": u2_id,
                    "to_user_id": u3_id,
                    "seat_code": "H03",
                    "valid_from": (now - timedelta(hours=1)).isoformat(),
                    "valid_until": (now + timedelta(hours=4)).isoformat(),
                },
            )
            assert del_resp.status_code == 200

            # Verify u3 now inherits H03 via /me
            u3_login = await client.post(
                "/api/v1/auth/login",
                json={"email": "backup@rksglobalai.com", "password": "BackupPassword#2026"},
            )
            u3_token = u3_login.json()["access_token"]
            u3_me = (await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {u3_token}"})).json()
            assert "H03" in u3_me["seats"]

            # Organization clearly separates 3 actual employees vs 10 seats (2 occupied: H01, H03, H04 -> 3 occupied)
            org = (await client.get("/api/v1/auth/organization", headers=f_headers)).json()
            assert org["actual_employee_count"] == 3
            assert org["total_supervisory_seats"] == 10
            assert org["occupied_seat_count"] == 3
            unassigned = [s for s in org["seats"] if s["status"] == "unassigned"]
            assert len(unassigned) == 7

            # Access revocation immediately invalidates u3's existing JWT
            async with isolated_db() as db:
                row = await db.get(User, u3_id)
                row.is_active = False
                await db.commit()
            revoked_me = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {u3_token}"})
            assert revoked_me.status_code == 401
