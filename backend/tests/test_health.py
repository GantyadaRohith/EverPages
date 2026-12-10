"""Health endpoint tests."""

from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_health_returns_service_metadata(client):
    response = await client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "EverPages API"
    assert body["version"] == "0.1.0"
    assert body["environment"] == "test"
    assert "timestamp" in body
    assert response.headers["X-Request-ID"]


@pytest.mark.asyncio
async def test_health_echoes_request_id(client):
    response = await client.get("/api/v1/health", headers={"X-Request-ID": "abc123"})
    assert response.headers["X-Request-ID"] == "abc123"


@pytest.mark.asyncio
async def test_database_health_reports_real_state(client, app_instance):
    response = await client.get("/api/v1/health/database")
    body = response.json()
    manager = app_instance.state.db_manager

    if manager.is_connected:
        assert response.status_code == 200
        assert body["connected"] is True
        assert body["status"] == "ok"
        assert body["latency_ms"] is not None
    else:
        assert response.status_code == 503
        assert body["connected"] is False
        assert body["status"] == "error"


@pytest.mark.asyncio
async def test_unknown_route_uses_error_envelope(client):
    response = await client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "http_404"


@pytest.mark.asyncio
async def test_openapi_documents_health(client):
    response = await client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/api/v1/health" in paths
    assert "/api/v1/health/database" in paths
