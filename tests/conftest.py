"""Pytest fixtures providing isolated temporary SQLite databases and reusable API clients/headers."""

import os
from pathlib import Path

from httpx import ASGITransport, AsyncClient
import pytest_asyncio

from backend.core.config import get_settings
from backend.core.database import Base, get_engine, get_session_factory, reset_engine
import backend.models  # noqa: F401


@pytest_asyncio.fixture
async def isolated_db(tmp_path: Path):
    db_path = tmp_path / "test_rks.db"
    os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_path.as_posix()}"
    os.environ["SYNC_DATABASE_URL"] = f"sqlite:///{db_path.as_posix()}"
    os.environ["APP_ENV"] = "test"
    os.environ.pop("POC_ALLOWLIST_ENABLED", None)
    get_settings.cache_clear()
    await reset_engine()

    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = get_session_factory()
    yield factory

    os.environ.pop("POC_ALLOWLIST_ENABLED", None)
    await reset_engine()
    get_settings.cache_clear()


@pytest_asyncio.fixture
async def poc_isolated_db(tmp_path: Path):
    db_path = tmp_path / "test_rks_poc.db"
    os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_path.as_posix()}"
    os.environ["SYNC_DATABASE_URL"] = f"sqlite:///{db_path.as_posix()}"
    os.environ["APP_ENV"] = "test"
    os.environ["POC_ALLOWLIST_ENABLED"] = "true"
    get_settings.cache_clear()
    await reset_engine()

    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = get_session_factory()
    yield factory

    os.environ.pop("POC_ALLOWLIST_ENABLED", None)
    await reset_engine()
    get_settings.cache_clear()


@pytest_asyncio.fixture
async def async_client(poc_isolated_db):
    from backend.main import create_app

    app = create_app()
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            yield client


@pytest_asyncio.fixture
async def founder_headers(async_client: AsyncClient) -> dict[str, str]:
    await async_client.post(
        "/api/v1/auth/bootstrap-founder",
        json={
            "email": "founder@rksglobalai.com",
            "full_name": "Ramakant Singh",
            "password": "FounderPassword#2026",
        },
    )
    login = await async_client.post(
        "/api/v1/auth/login",
        json={"email": "founder@rksglobalai.com", "password": "FounderPassword#2026"},
    )
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest_asyncio.fixture
async def sales_headers(async_client: AsyncClient, founder_headers: dict[str, str]) -> dict[str, str]:
    await async_client.post(
        "/api/v1/auth/users",
        headers=founder_headers,
        json={
            "full_name": "Sales Manager",
            "username": "sales.h03",
            "email": "sales@rksglobalai.com",
            "password": "SalesPassword#2026",
            "org_role": "manager",
            "department_code": "SAL",
            "seat_codes": ["H03"],
        },
    )
    login = await async_client.post(
        "/api/v1/auth/login",
        json={"email": "sales@rksglobalai.com", "password": "SalesPassword#2026"},
    )
    return {"Authorization": f"Bearer {login.json()['access_token']}"}
