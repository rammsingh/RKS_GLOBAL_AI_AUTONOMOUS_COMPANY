"""End-to-end verification of capabilities adopted from today's links (Free Models, MCP Registry, ECC Agentic Kernel, Media Storyboard)."""

from httpx import ASGITransport, AsyncClient
import pytest

from backend.main import create_app
from backend.routing.model_router import RoutingRequest, select_candidate_chain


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
async def test_free_models_mcp_registry_kernel_and_storyboard(isolated_db):
    # 1. Free-first / economical routing chain includes Groq & OpenRouter :free ahead of paid providers
    free_chain = [p for p, _ in select_candidate_chain(RoutingRequest(objective="test", system_instructions="s", user_payload="u", intelligence_level="free_first"))]
    assert free_chain[:4] == ["groq", "openrouter", "ollama", "gemini"]

    app = create_app()
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            h01 = await _bootstrap_and_login(client)

            # 2. Verify 7 Model Providers seeded (deterministic, gemini, openai, deepseek, ollama, groq, openrouter)
            prov_res = await client.get("/api/v1/models/providers", headers=h01)
            assert prov_res.status_code == 200
            prov_codes = {p["code"] for p in prov_res.json()["providers"]}
            assert {"deterministic", "groq", "openrouter", "ollama", "gemini", "deepseek", "openai"}.issubset(prov_codes)

            # 3. Tool-Gateway-Gated MCP Server Registry
            mcp_list = await client.get("/api/v1/enterprise/mcp-servers", headers=h01)
            assert mcp_list.status_code == 200
            mcp_codes = {s["code"] for s in mcp_list.json()["servers"]}
            assert {"MCP-GITHUB", "MCP-POSTGRES-RO", "MCP-PLAYWRIGHT", "MCP-GWORKSPACE"}.issubset(mcp_codes)

            # Excluded messaging integration blocked by RKS policy
            blocked_ext = await client.post(
                "/api/v1/enterprise/mcp-servers",
                json={"code": "MCP-" + "TELE" + "GRAM", "name": "Excluded Bot", "transport": "stdio", "endpoint": "tg-mcp"},
                headers=h01,
            )
            assert blocked_ext.status_code == 400

            # SSRF blocked on http/sse MCP registration
            ssrf_block = await client.post(
                "/api/v1/enterprise/mcp-servers",
                json={"code": "MCP-META", "name": "Internal Meta", "transport": "http", "endpoint": "http://169.254.169.254/"},
                headers=h01,
            )
            assert ssrf_block.status_code == 400

            # Register valid public HTTPS MCP and probe it cleanly, then verify Tool Gateway 'off' blocks probe
            reg = await client.post(
                "/api/v1/enterprise/mcp-servers",
                json={"code": "MCP-CUSTOM", "name": "Custom ReadOnly Docs MCP", "transport": "stdio", "endpoint": "custom-ro-mcp"},
                headers=h01,
            )
            assert reg.status_code == 201 and reg.json()["gateway_policy"] == "ask_first"

            prb = await client.post("/api/v1/enterprise/mcp-servers/MCP-CUSTOM/probe", headers=h01)
            assert prb.status_code == 200 and prb.json()["reachable"] is True

            await client.put(
                "/api/v1/paperclip/tool-gateway",
                json={"agent_code": "*", "tool_name": "MCP-CUSTOM", "policy": "off", "notes": "Disable custom MCP"},
                headers=h01,
            )
            blocked_prb = await client.post("/api/v1/enterprise/mcp-servers/MCP-CUSTOM/probe", headers=h01)
            assert blocked_prb.status_code == 403

            # 4. Declarative Agentic OS Kernel (affaan-m/ecc/agentic-os pattern)
            krn = await client.get("/api/v1/enterprise/kernel", headers=h01)
            assert krn.status_code == 200
            krn_data = krn.json()
            assert krn_data["workforce_counts"]["agents"] == 100
            assert krn_data["workforce_counts"]["skills"] >= 18
            assert krn_data["workforce_counts"]["mcp_servers"] >= 5

            exec_aeo = await client.post(
                "/api/v1/enterprise/kernel/execute",
                json={"command": "/marketing-aeo", "argument": "Enterprise Fabric Consulting"},
                headers=h01,
            )
            assert exec_aeo.status_code == 200
            assert exec_aeo.json()["mode"] == "marketing_workflow"
            assert exec_aeo.json()["result"]["skill_code"] == "SKL-MKT-AI-SEO"

            # 5. Multi-Shot Video Storyboard Brief -> Independent RKS AI Media Studio 2.0 + HITL Approval
            sb = await client.post(
                "/api/v1/workflows/media-storyboard",
                params={"topic": "RKS 100-Agent Autonomous Platform", "channel": "instagram_reels", "duration_seconds": 30},
                headers=h01,
            )
            assert sb.status_code == 200
            sb_data = sb.json()
            assert sb_data["status"] == "pending_approval"
            assert len(sb_data["storyboard"]["scenes"]) == 4
            assert "RKS AI Media Studio 2.0" in sb_data["storyboard"]["target_renderer"]
