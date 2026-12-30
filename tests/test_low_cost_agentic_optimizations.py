"""Tests for low-cost multi-task agentic optimizations: LLM cache, ₹0 signal pre-filter & confidence learnings."""

from httpx import ASGITransport, AsyncClient
import pytest

from backend.core.config import get_settings
from backend.main import create_app
from backend.routing.model_router import RoutingRequest, clear_router_cache, route_and_execute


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
async def test_low_cost_router_cache_signal_prefilter_and_confidence_learnings(isolated_db):
    clear_router_cache()
    app = create_app()
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            h01 = await _bootstrap_and_login(client)

            # 1. Confidence-scored Learning creation + Founder Boost & Dismiss
            mem_res = await client.post(
                "/api/v1/enterprise/memory",
                json={
                    "title": "B2B Fabric posts convert best",
                    "raw_text": "Technical Microsoft Fabric architecture posts outperform generic hype.",
                    "layer": "L3_KNOWLEDGE",
                    "partition": "learnings",
                    "confidence_score": 0.65,
                },
                headers=h01,
            )
            assert mem_res.status_code == 201
            mem_id = mem_res.json()["id"]

            boost = await client.post(
                f"/api/v1/enterprise/memory/{mem_id}/learning",
                json={"action": "boost"},
                headers=h01,
            )
            assert boost.status_code == 200
            assert boost.json()["confidence_score"] == pytest.approx(0.85, rel=1e-3)
            assert boost.json()["ceo_boosted"] is True

            search_mem = await client.get("/api/v1/enterprise/memory?q=Fabric", headers=h01)
            assert search_mem.status_code == 200
            matched = [e for e in search_mem.json()["entries"] if e["id"] == mem_id]
            assert len(matched) == 1 and matched[0]["ceo_boosted"] is True

            dismiss = await client.post(
                f"/api/v1/enterprise/memory/{mem_id}/learning",
                json={"action": "dismiss"},
                headers=h01,
            )
            assert dismiss.status_code == 200
            assert dismiss.json()["confidence_score"] == 0.0
            assert dismiss.json()["is_active"] is False

            # 2. Zero-cost signal pre-filter (blocks private SSRF IP + filters noise for ₹0)
            sig = await client.post(
                "/api/v1/enterprise/signals/prefilter",
                json={
                    "min_score": 0.35,
                    "store_qualified": True,
                    "signals": [
                        {
                            "title": "UK Enterprise looking for Microsoft Fabric migration & Power BI",
                            "summary": "RFP for Lakehouse data engineering and SSRS replacement",
                            "url": "https://example.com/rfp",
                        },
                        {
                            "title": "Random celebrity gossip post",
                            "summary": "No consulting relevance",
                            "url": "https://example.com/noise",
                        },
                        {
                            "title": "SSRF Microsoft Fabric trap",
                            "summary": "Should block internal metadata URL",
                            "url": "http://169.254.169.254/latest/meta-data",
                        },
                    ],
                },
                headers=h01,
            )
            assert sig.status_code == 200
            sig_data = sig.json()
            assert sig_data["llm_cost_inr"] == 0.0
            assert sig_data["qualified_count"] == 1
            assert sig_data["skipped_count"] == 2
            assert sig_data["qualified"][0]["suggested_department"] == "SAL"

        # 3. Direct LLM Response Cache test (repeat query hits cache at ₹0.00 cost)
        async with isolated_db() as db:
            tenant_id = get_settings().tenant_id
            req = RoutingRequest(
                objective="Classify B2B Fabric opportunity",
                system_instructions="Return JSON classification.",
                user_payload="Client wants Microsoft Fabric Lakehouse migration.",
                intelligence_level="standard",
                complexity="low",
            )
            r1 = await route_and_execute(db, tenant_id, req)
            r2 = await route_and_execute(db, tenant_id, req)
            assert r1.cache_hit is False
            assert r2.cache_hit is True
            assert r2.actual_cost_inr == 0.0
            assert r1.output_text == r2.output_text
