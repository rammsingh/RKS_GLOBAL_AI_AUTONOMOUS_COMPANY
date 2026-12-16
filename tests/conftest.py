"""Pytest fixtures providing isolated temporary SQLite databases per test module."""

import os
from pathlib import Path
import tempfile

import pytest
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
    get_settings.cache_clear()
    await reset_engine()

    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = get_session_factory()
    yield factory

    await reset_engine()
    get_settings.cache_clear()
