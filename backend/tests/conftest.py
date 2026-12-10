"""Pytest fixtures for the EverPages backend."""

from __future__ import annotations

import base64
import os
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

# Use an isolated test database before the app imports its settings.
TEST_DB_NAME = os.environ.get("EVERPAGES_TEST_DB", "everpages_test")
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("MONGODB_DB_NAME", TEST_DB_NAME)
os.environ.setdefault("MONGODB_SERVER_SELECTION_TIMEOUT_MS", "2000")
os.environ.setdefault("LOG_LEVEL", "WARNING")
os.environ.setdefault(
    "CONTENT_ENCRYPTION_KEY",
    base64.urlsafe_b64encode(b"test-content-key-32-bytes-long!!").decode("ascii"),
)
os.environ.setdefault("CONTENT_ENCRYPTION_KEY_ID", "test-v1")

from app.core.config import get_settings  # noqa: E402
from app.database.indexes import init_indexes  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture(scope="session")
def settings():
    return get_settings()


@pytest_asyncio.fixture
async def app_instance() -> AsyncIterator:
    application = create_app()
    async with application.router.lifespan_context(application):
        yield application


@pytest_asyncio.fixture
async def client(app_instance) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app_instance)
    async with AsyncClient(transport=transport, base_url="http://testserver") as http_client:
        yield http_client


@pytest_asyncio.fixture
async def db_manager(app_instance):
    """The live DatabaseManager, or skip dependent tests when offline."""
    manager = app_instance.state.db_manager
    if not manager.is_connected:
        pytest.skip("MongoDB is not reachable; database tests skipped.")
    return manager


@pytest_asyncio.fixture
async def clean_test_db(db_manager):
    """Reset the isolated test database, then recreate its indexes."""
    database_name = get_settings().mongodb_db_name
    await db_manager.client.drop_database(database_name)
    await init_indexes(db_manager.database)
    yield
    await db_manager.client.drop_database(database_name)
