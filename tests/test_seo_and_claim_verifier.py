"""Tests for ₹0 Sitemap/On-Page SEO Auditor & Pre-Approval Claim Verification Ledger."""

from httpx import ASGITransport, AsyncClient
import pytest

from backend.core.config import get_settings
from backend.main import create_app
from backend.orchestration.claim_verifier import verify_marketing_claims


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
async def test_seo_auditor_and_pre_approval_claim_ledger(isolated_db):
    app = create_app()
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            h01 = await _bootstrap_and_login(client)

            # 1. Offline HTML audit detects missing JSON-LD AEO schema, canonical, H1, and meta description at ₹0 AI cost
            weak_html = "<html><head><title>Short</title></head><body><p>Tiny page</p></body></html>"
            res1 = await client.post(
                "/api/v1/enterprise/seo/audit",
                json={"url": "https://rksglobal.co.in", "html_content": weak_html, "save_to_memory": True},
                headers=h01,
            )
            assert res1.status_code == 200
            d1 = res1.json()
            assert d1["llm_cost_inr"] == 0.0
            assert d1["pages_audited"] == 1
            codes1 = {i["code"] for i in d1["primary_report"]["issues"]}
            assert {"MISSING_JSONLD_AEO", "MISSING_CANONICAL", "MISSING_H1", "MISSING_META_DESC"}.issubset(codes1)
            assert d1["memory_entry_id"] is not None

            # 2. Well-structured AEO page scores high
            strong_html = """
            <html>
              <head>
                <title>RKS Global AI Consulting — Enterprise AI &amp; Fabric</title>
                <meta name="description" content="Production-grade Enterprise AI, Microsoft Fabric Lakehouse, Power BI and autonomous agent workflows for global teams." />
                <meta name="viewport" content="width=device-width, initial-scale=1" />
                <meta property="og:title" content="RKS Global AI Consulting" />
                <link rel="canonical" href="https://rksglobal.co.in/" />
                <script type="application/ld+json">{"@type":"Organization","name":"RKS Global AI"}</script>
              </head>
              <body>
                <h1>Enterprise AI &amp; Microsoft Fabric Modernization</h1>
                <p>""" + ("RKS Global AI builds production AI and Microsoft Fabric data platforms. " * 25) + """</p>
              </body>
            </html>
            """
            res2 = await client.post(
                "/api/v1/enterprise/seo/audit",
                json={"url": "https://rksglobal.co.in/services", "html_content": strong_html, "save_to_memory": False},
                headers=h01,
            )
            assert res2.status_code == 200
            assert res2.json()["average_seo_score"] == 100.0

            # 3. Sitemap XML parsing blocks loopback SSRF URLs cleanly
            sitemap_xml = """
            <urlset>
              <url><loc>https://rksglobal.co.in/fabric</loc></url>
              <url><loc>http://127.0.0.1:8000/internal</loc></url>
              <url><loc>http://169.254.169.254/latest/meta-data</loc></url>
            </urlset>
            """
            res3 = await client.post(
                "/api/v1/enterprise/seo/audit",
                json={"html_content": sitemap_xml, "save_to_memory": False},
                headers=h01,
            )
            assert res3.status_code == 200
            assert res3.json()["sitemap_urls_discovered"] == ["https://rksglobal.co.in/fabric"]

            # 4. SSRF private IP blocked on live URL fetch
            ssrf_res = await client.post(
                "/api/v1/enterprise/seo/audit",
                json={"url": "http://169.254.169.254/latest/meta-data"},
                headers=h01,
            )
            assert ssrf_res.status_code == 400

            # 5. Marketing workflow attaches Claim Verification Receipt to Approval supporting_data
            wf = await client.post(
                "/api/v1/workflows/marketing-content",
                params={
                    "campaign_name": "SEO Ledger Verification",
                    "channel": "linkedin",
                    "topic": "Microsoft Fabric",
                    "skill_code": "SKL-MKT-AI-SEO",
                },
                headers=h01,
            )
            assert wf.status_code == 200
            assert wf.json()["claim_verification"]["status"] in {"clean", "needs_human_review"}

            apps = (await client.get("/api/v1/approvals", headers=h01)).json()["approvals"]
            target_app = next(a for a in apps if a["id"] == wf.json()["approval_id"])
            assert "claim_verification" in target_app["supporting_data"]

        # 6. Direct claim verifier flags unsupported absolute hype & ungrounded rupee figures
        async with isolated_db() as db:
            tenant_id = get_settings().tenant_id
            bad = await verify_marketing_claims(
                db,
                tenant_id,
                "Get 100% guaranteed #1 ranking and lifetime free AI for only ₹9,999 with 100 agents!",
            )
            assert bad["status"] == "needs_human_review"
            assert bad["flagged_count"] >= 3
            assert bad["verified_count"] >= 1
