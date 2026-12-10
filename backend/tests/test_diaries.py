"""Diary and contribution endpoint tests (real MongoDB, isolated database)."""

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


async def sign_in(client, account):
    client.cookies.clear()
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": account["email"], "password": account["password"]},
    )
    assert response.status_code == 200, response.text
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
        json={"title": "Winter Notes", "description": "New season", "privacy": "unlisted"},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Winter Notes"
    assert updated.json()["privacy"] == "unlisted"
    assert updated.json()["slug"] == diary["slug"], "slug stays stable when the title changes"

    removed = await client.delete(f"/api/v1/diaries/{diary['id']}")
    assert removed.status_code == 204
    assert (await client.get(f"/api/v1/diaries/{diary['id']}")).status_code == 404


@pytest.mark.asyncio
async def test_friend_writes_one_entry_and_count_tracks_it(client, clean_test_db):
    await register(client, OWNER)
    diary = await create_diary(client, privacy="public")
    owner_id = diary["owner_id"]

    await register(client, FRIEND)
    entry = await client.post(
        f"/api/v1/diaries/{diary['id']}/contributions",
        json={"content": "You always made me laugh.", "entry_type": "memory"},
    )
    assert entry.status_code == 201, entry.text
    body = entry.json()
    assert body["author_name"] == "Friend"
    assert body["status"] == "published"
    assert body["content"].startswith("You always made me laugh")

    duplicate = await client.post(
        f"/api/v1/diaries/{diary['id']}/contributions",
        json={"content": "A second entry."},
    )
    assert duplicate.status_code == 409

    await sign_in(client, OWNER)
    listed = await client.get(f"/api/v1/diaries/{diary['id']}/contributions")
    assert listed.status_code == 200
    assert listed.json()["meta"]["total"] == 1

    refreshed = await client.get(f"/api/v1/diaries/{diary['id']}")
    assert refreshed.json()["contribution_count"] == 1
    assert refreshed.json()["owner_id"] == owner_id


@pytest.mark.asyncio
async def test_owner_cannot_write_in_own_diary(client, clean_test_db):
    await register(client, OWNER)
    diary = await create_diary(client, privacy="public")

    response = await client.post(
        f"/api/v1/diaries/{diary['id']}/contributions",
        json={"content": "Talking to myself."},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_friend_cannot_write_in_a_private_diary(client, clean_test_db):
    await register(client, OWNER)
    diary = await create_diary(client)
    await register(client, FRIEND)

    response = await client.post(
        f"/api/v1/diaries/{diary['id']}/contributions",
        json={"content": "Not allowed."},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_author_edits_and_owner_moderates(client, clean_test_db):
    await register(client, OWNER)
    diary = await create_diary(client, privacy="public")
    await register(client, FRIEND)
    entry = (
        await client.post(
            f"/api/v1/diaries/{diary['id']}/contributions",
            json={"content": "First draft.", "title": "For you"},
        )
    ).json()

    edited = await client.patch(
        f"/api/v1/diaries/{diary['id']}/contributions/{entry['id']}",
        json={"content": "Final draft, kept for always."},
    )
    assert edited.status_code == 200
    assert edited.json()["content"] == "Final draft, kept for always."

    await sign_in(client, OWNER)
    hidden = await client.patch(
        f"/api/v1/diaries/{diary['id']}/contributions/{entry['id']}/status",
        json={"status": "hidden"},
    )
    assert hidden.status_code == 200
    assert hidden.json()["status"] == "hidden"

    unauthorised = await client.patch(
        f"/api/v1/diaries/{diary['id']}/contributions/{entry['id']}",
        json={"content": "Owner cannot rewrite a friend's words."},
    )
    assert unauthorised.status_code == 403


@pytest.mark.asyncio
async def test_hidden_entries_are_not_served_to_friends(client, clean_test_db):
    await register(client, OWNER)
    diary = await create_diary(client, privacy="public")
    await register(client, FRIEND)
    entry = (
        await client.post(
            f"/api/v1/diaries/{diary['id']}/contributions",
            json={"content": "Visible first."},
        )
    ).json()

    await sign_in(client, OWNER)
    await client.patch(
        f"/api/v1/diaries/{diary['id']}/contributions/{entry['id']}/status",
        json={"status": "hidden"},
    )

    await sign_in(client, FRIEND)
    listed = await client.get(f"/api/v1/diaries/{diary['id']}/contributions")
    assert listed.json()["data"] == []

    # Friends read the shared book by slug, not through the owner route.
    visible = await client.get(f"/api/v1/diaries/public/{diary['slug']}")
    assert visible.status_code == 200
    assert visible.json()["contribution_count"] == 1


@pytest.mark.asyncio
async def test_owner_can_remove_entry_and_count_decreases(client, clean_test_db):
    await register(client, OWNER)
    diary = await create_diary(client, privacy="public")
    await register(client, FRIEND)
    entry = (
        await client.post(
            f"/api/v1/diaries/{diary['id']}/contributions",
            json={"content": "Remove me."},
        )
    ).json()

    await sign_in(client, OWNER)
    removed = await client.delete(
        f"/api/v1/diaries/{diary['id']}/contributions/{entry['id']}"
    )
    assert removed.status_code == 204
    refreshed = await client.get(f"/api/v1/diaries/{diary['id']}")
    assert refreshed.json()["contribution_count"] == 0


@pytest.mark.asyncio
async def test_deleting_a_diary_removes_its_contributions(client, clean_test_db, db_manager):
    await register(client, OWNER)
    diary = await create_diary(client, privacy="public")
    await register(client, FRIEND)
    entry = (
        await client.post(
            f"/api/v1/diaries/{diary['id']}/contributions",
            json={"content": "Kept until the book closes."},
        )
    ).json()

    await sign_in(client, OWNER)
    assert (await client.delete(f"/api/v1/diaries/{diary['id']}")).status_code == 204

    remaining = await db_manager.database["contributions"].count_documents({})
    assert remaining == 0
    assert entry["id"]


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
        "/api/v1/diaries/{diary_id}/contributions/{contribution_id}",
    ]:
        assert path in paths
