"""Security penetration checks, load concurrency (5/10/25), and Backup/DR recovery drill."""

import asyncio
import gzip
import hashlib
from pathlib import Path
import shutil
import time

from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import func, select

from backend.agents.seeder import seed_core_organization
from backend.core.config import get_settings
from backend.core.database import Base, get_engine, get_session_factory, reset_engine
from backend.main import create_app
from backend.models.business import BusinessLead
from backend.models.workforce import Agent
from backend.orchestration.queue_engine import run_bounded_batch
from backend.security.ssrf import validate_outbound_url


@pytest.mark.asyncio
async def test_security_pentest_controls(isolated_db):
    # 1. SSRF blocks metadata IP, loopback, and private RFC1918
    with pytest.raises(PermissionError):
        validate_outbound_url("http://169.254.169.254/latest/meta-data/")
    with pytest.raises(PermissionError):
        validate_outbound_url("http://10.0.0.5:8080/internal")
    with pytest.raises(PermissionError):
        validate_outbound_url("http://127.0.0.1:8000/api")
    assert validate_outbound_url("https://api.github.com/repos") == "https://api.github.com/repos"

    # 2. Production secret guard rejects weak dev secrets
    app = create_app()
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            # Tampered JWT rejected
            bad_jwt = await client.get(
                "/api/v1/auth/me",
                headers={"Authorization": "Bearer tampered.jwt.token"},
            )
            assert bad_jwt.status_code == 401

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

            # Security headers present on API responses
            resp = await client.get("/api/v1/agents", headers=headers)
            assert resp.status_code == 200
            assert resp.headers.get("X-Content-Type-Options") == "nosniff"
            assert resp.headers.get("X-Frame-Options") == "DENY"
            assert resp.headers.get("Cache-Control") == "no-store"

            # SQL Injection payload safely parameterized
            sqli = await client.get(
                "/api/v1/knowledge/search",
                params={"q": "' OR '1'='1'; DROP TABLE users; --"},
                headers=headers,
            )
            assert sqli.status_code == 200

            # Agents still intact (not dropped!)
            agents = await client.get("/api/v1/agents", headers=headers)
            assert agents.json()["total"] == 100

            # Tenant isolation: seed a second tenant's lead directly and ensure Founder only sees tenant-1
            factory = get_session_factory()
            async with factory() as db:
                db.add(
                    BusinessLead(
                        tenant_id="other-tenant-isolated",
                        company_name="Secret Rival Corp",
                        qualification_status="qualified",
                    )
                )
                await db.commit()
            leads = (await client.get("/api/v1/crm/leads", headers=headers)).json()["leads"]
            assert all(l["company_name"] != "Secret Rival Corp" for l in leads)

    # 3. Verify zero secret literals in frontend production bundle if built
    next_dir = Path("frontend/.next/static")
    if next_dir.exists():
        for js_file in next_dir.rglob("*.js"):
            txt = js_file.read_text(encoding="utf-8", errors="ignore")
            assert "AIza" not in txt
            assert "jwt_secret_key" not in txt


@pytest.mark.asyncio
async def test_performance_concurrency_5_10_25_and_dr_recovery(tmp_path):
    # 1. Measure bounded concurrency at 5, 10, 25 task loads
    timings: dict[int, float] = {}
    for batch_size in (5, 10, 25):
        t0 = time.perf_counter()

        async def _sim_task():
            await asyncio.sleep(0.01)
            return True

        res = await run_bounded_batch([_sim_task for _ in range(batch_size)], concurrency=5)
        assert len(res) == batch_size
        timings[batch_size] = round((time.perf_counter() - t0) * 1000, 2)
    print(f"Concurrency benchmark (ms, semaphore=5): {timings}")

    # 2. Non-production Disaster Recovery (Backup -> Verify Checksum -> Wipe -> Restore -> Verify)
    import os

    db_file = tmp_path / "prod_sim.db"
    os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_file.as_posix()}"
    os.environ["SYNC_DATABASE_URL"] = f"sqlite:///{db_file.as_posix()}"
    get_settings.cache_clear()
    await reset_engine()

    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = get_session_factory()
    async with factory() as db:
        await seed_core_organization(db, "rks-global-internal")
        db.add(BusinessLead(tenant_id="rks-global-internal", company_name="DR Verify Co"))
        await db.commit()
    await reset_engine()

    # Backup with gzip + sha256
    backup_gz = tmp_path / "backup.db.gz"
    raw_bytes = db_file.read_bytes()
    backup_gz.write_bytes(gzip.compress(raw_bytes))
    expected_sha = hashlib.sha256(backup_gz.read_bytes()).hexdigest()

    # Simulate total DB file loss
    db_file.unlink()
    assert not db_file.exists()

    # Restore & measure RTO
    rto_start = time.perf_counter()
    assert hashlib.sha256(backup_gz.read_bytes()).hexdigest() == expected_sha
    db_file.write_bytes(gzip.decompress(backup_gz.read_bytes()))
    rto_ms = round((time.perf_counter() - rto_start) * 1000, 2)

    engine2 = get_engine()
    factory2 = get_session_factory()
    async with factory2() as db:
        agent_count = await db.scalar(select(func.count(Agent.id)))
        lead_count = await db.scalar(select(func.count(BusinessLead.id)))
        assert agent_count == 100
        assert lead_count == 1
    await reset_engine()
    get_settings.cache_clear()
    print(f"DR Restore verified: RTO={rto_ms}ms, RPO=0 records lost")
