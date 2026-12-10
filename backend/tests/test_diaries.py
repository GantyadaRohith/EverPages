"""Diary endpoint tests (real MongoDB, isolated database)."""

from __future__ import annotations

import pytest

from app.core.config import settings

OWNER = {
    "email": "owner@example.com",
    "username": "owner_writer",
    "display_name": "Owner",
    "password": "owner-passphrase-2026",
}
FRIEND = {
    "email": "friend@example.com",
    "username": "friend_writer",
    "display_name": "Friend",
    "password": "friend-passphrase-2026",
}


async def register(client, account):
    response = await client.post("/api/v1/auth/register", json=account)
    assert response.status_code == 201, response.text
    return response.json()["user"]


async def create_diary(client, **overrides):
    payload = {"title": "Summer of 2026", **overrides}
    response = await client.post("/api/v1/diaries", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


@pytest.mark.asyncio
async def test_create_and_read_own_diary(client, clean_test_db):
    await register(client, OWNER)
    diary = await create_diary(client, description="Words from my people.")

    assert diary["title"] == "Summer of 2026"
    assert diary["slug"] == "summer-of-2026"
    assert diary["privacy"] == "private"
    assert diary["status"] == "active"
    assert diary["contribution_count"] == 0
    assert diary["allow_anonymous"] is True
    assert diary["requires_password"] is False

    fetched = await client.get(f"/api/v1/diaries/{diary['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == diary["id"]


@pytest.mark.asyncio
async def test_slugs_are_unique(client, clean_test_db):
    await register(client, OWNER)
    first = await create_diary(client, title="Same Title")
    second = await create_diary(client, title="Same Title")

    assert first["slug"] == "same-title"
    assert second["slug"] != first["slug"]


@pytest.mark.asyncio
async def test_list_is_owner_scoped_and_paginated(client, clean_test_db):
    await register(client, OWNER)
    for index in range(3):
        await create_diary(client, title=f"Book {index}")

    page_one = await client.get("/api/v1/diaries", params={"per_page": 2})
    body = page_one.json()
    assert page_one.status_code == 200
    assert len(body["data"]) == 2
    assert body["meta"] == {"page": 1, "per_page": 2, "total": 3, "has_more": True}

    page_two = await client.get("/api/v1/diaries", params={"page": 2, "per_page": 2})
    assert len(page_two.json()["data"]) == 1

    await register(client, FRIEND)
    other = await client.get("/api/v1/diaries")
    assert other.json()["meta"]["total"] == 0


@pytest.mark.asyncio
async def test_another_user_cannot_read_or_change_a_private_diary(client, clean_test_db):
    await register(client, OWNER)
    diary = await create_diary(client)
    await register(client, FRIEND)

    assert (await client.get(f"/api/v1/diaries/{diary['id']}")).status_code == 404
    assert (
        await client.patch(f"/api/v1/diaries/{diary['id']}", json={"title": "Mine"})
    ).status_code == 404
    assert (await client.delete(f"/api/v1/diaries/{diary['id']}")).status_code == 404
    assert (
        await client.get(f"/api/v1/diaries/{diary['id']}/contributions")
    ).status_code == 404


@pytest.mark.asyncio
async def test_public_diary_is_readable_by_slug(client, clean_test_db):
    await register(client, OWNER)
    private = await create_diary(client, title="Private Book")
    shared = await create_diary(client, title="Shared Book", privacy="public")
    await register(client, FRIEND)

    assert (
        await client.get(f"/api/v1/diaries/public/{private['slug']}")
    ).status_code == 404

    visible = await client.get(f"/api/v1/diaries/public/{shared['slug']}")
    assert visible.status_code == 200
    assert visible.json()["id"] == shared["id"]


@pytest.mark.asyncio
async def test_update_and_delete_own_diary(client, clean_test_db, db_manager):
    await register(client, OWNER)
    diary = await create_diary(client)

    updated = await client.patch(
        f"/api/v1/diaries/{diary['id']}",
        json={
            "title": "Winter Notes",
            "description": "New season",
            "privacy": "unlisted",
            "allow_anonymous": False,
            "moderation_enabled": True,
            "show_entries_publicly": True,
        },
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["title"] == "Winter Notes"
    assert body["privacy"] == "unlisted"
    assert body["allow_anonymous"] is False
    assert body["moderation_enabled"] is True
    assert body["show_entries_publicly"] is True
    assert body["slug"] == diary["slug"], "slug stays stable when the title changes"

    protected = await client.patch(
        f"/api/v1/diaries/{diary['id']}", json={"password": "a-long-book-password"}
    )
    assert protected.status_code == 200
    assert protected.json()["requires_password"] is True

    removed = await client.delete(f"/api/v1/diaries/{diary['id']}")
    assert removed.status_code == 204
    assert (await client.get(f"/api/v1/diaries/{diary['id']}")).status_code == 404
    assert await db_manager.database["diaries"].count_documents({}) == 0


@pytest.mark.asyncio
async def test_diary_endpoints_require_a_session(client, clean_test_db):
    client.cookies.clear()
    assert (await client.get("/api/v1/diaries")).status_code == 401
    assert (
        await client.post("/api/v1/diaries", json={"title": "Anonymous"})
    ).status_code == 401


@pytest.mark.asyncio
async def test_validation_envelope_for_empty_title(client, clean_test_db):
    await register(client, OWNER)
    response = await client.post("/api/v1/diaries", json={"title": ""})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert settings.api_v1_prefix in "/api/v1"


@pytest.mark.asyncio
async def test_diary_endpoints_are_documented(client):
    paths = (await client.get("/openapi.json")).json()["paths"]
    for path in [
        "/api/v1/diaries",
        "/api/v1/diaries/{diary_id}",
        "/api/v1/diaries/public/{slug}",
        "/api/v1/diaries/{diary_id}/contributions",
        "/api/v1/diaries/{diary_id}/contributions/{contribution_id}/flags",
        "/api/v1/public/diaries/{slug}",
        "/api/v1/public/diaries/{slug}/unlock",
        "/api/v1/public/diaries/{slug}/contributions",
        "/api/v1/internal/run-scheduler",
    ]:
        assert path in paths
