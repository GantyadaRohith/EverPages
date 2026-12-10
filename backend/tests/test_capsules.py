"""Time capsule endpoint tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from bson import ObjectId

OWNER = {
    "email": "capsule-owner@example.com",
    "username": "capsule_owner",
    "display_name": "Capsule Owner",
    "password": "capsule-passphrase-2026",
}
OTHER = {
    "email": "capsule-other@example.com",
    "username": "capsule_other",
    "display_name": "Other Person",
    "password": "other-passphrase-2026",
}


async def register(client, account):
    response = await client.post("/api/v1/auth/register", json=account)
    assert response.status_code == 201, response.text
    return response.json()["user"]


async def make_diary(client, title="Sealed Book"):
    response = await client.post("/api/v1/diaries", json={"title": title})
    assert response.status_code == 201, response.text
    return response.json()


def future(days: int = 365) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


@pytest.mark.asyncio
async def test_create_seals_content_until_the_date(client, clean_test_db):
    await register(client, OWNER)
    diary = await make_diary(client)

    response = await client.post(
        "/api/v1/capsules",
        json={
            "diary_id": diary["id"],
            "title": "Open when you miss home",
            "content": "The kitchen always smelled of cardamom.",
            "unlock_at": future(),
        },
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["is_locked"] is True
    assert body["content"] is None
    assert body["title"] == "Open when you miss home"


@pytest.mark.asyncio
async def test_past_unlock_date_is_rejected(client, clean_test_db):
    await register(client, OWNER)
    diary = await make_diary(client)

    response = await client.post(
        "/api/v1/capsules",
        json={
            "diary_id": diary["id"],
            "title": "Too late",
            "content": "This should not be sealed.",
            "unlock_at": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),
        },
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


@pytest.mark.asyncio
async def test_capsule_needs_your_own_diary(client, clean_test_db):
    await register(client, OWNER)
    diary = await make_diary(client)
    await register(client, OTHER)

    response = await client.post(
        "/api/v1/capsules",
        json={
            "diary_id": diary["id"],
            "title": "Not mine",
            "content": "Nope.",
            "unlock_at": future(),
        },
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_list_hides_content_and_is_owner_scoped(client, clean_test_db):
    await register(client, OWNER)
    diary = await make_diary(client)
    await client.post(
        "/api/v1/capsules",
        json={
            "diary_id": diary["id"],
            "title": "Later",
            "content": "Secret words",
            "unlock_at": future(),
        },
    )

    listed = await client.get("/api/v1/capsules")
    assert listed.status_code == 200
    assert listed.json()["meta"]["total"] == 1
    assert listed.json()["data"][0]["content"] is None
    assert listed.json()["data"][0]["is_locked"] is True

    await register(client, OTHER)
    assert (await client.get("/api/v1/capsules")).json()["meta"]["total"] == 0


@pytest.mark.asyncio
async def test_content_appears_after_the_unlock_date(client, clean_test_db, db_manager):
    await register(client, OWNER)
    diary = await make_diary(client)
    created = (
        await client.post(
            "/api/v1/capsules",
            json={
                "diary_id": diary["id"],
                "title": "A year later",
                "content": "You were braver than you knew.",
                "unlock_at": future(),
            },
        )
    ).json()

    stored = await db_manager.database["time_capsules"].find_one(
        {"_id": ObjectId(created["id"])}
    )
    assert stored is not None
    assert "content" not in stored
    assert stored["content_ciphertext"].startswith("enc:v1:")
    assert "braver" not in stored["content_ciphertext"]

    locked = await client.get(f"/api/v1/capsules/{created['id']}")
    assert locked.json()["is_locked"] is True
    assert locked.json()["content"] is None

    # Move the unlock date into the past to simulate time passing.
    await db_manager.database["time_capsules"].update_one(
        {"_id": ObjectId(created["id"])},
        {"$set": {"unlock_at": datetime.now(timezone.utc) - timedelta(minutes=1)}},
    )

    opened = await client.get(f"/api/v1/capsules/{created['id']}")
    assert opened.status_code == 200
    assert opened.json()["is_locked"] is False
    assert opened.json()["content"] == "You were braver than you knew."


@pytest.mark.asyncio
async def test_legacy_plaintext_capsule_still_reads(client, clean_test_db, db_manager):
    owner = await register(client, OWNER)
    diary = await make_diary(client)
    now = datetime.now(timezone.utc)
    inserted = await db_manager.database["time_capsules"].insert_one(
        {
            "owner_id": ObjectId(owner["id"]),
            "diary_id": ObjectId(diary["id"]),
            "title": "Old plaintext note",
            "content": "Written before encryption existed.",
            "unlock_at": now - timedelta(minutes=1),
            "is_unlocked": True,
            "created_at": now - timedelta(days=30),
            "updated_at": now - timedelta(days=30),
        }
    )

    response = await client.get(f"/api/v1/capsules/{inserted.inserted_id}")

    assert response.status_code == 200, response.text
    assert response.json()["content"] == "Written before encryption existed."


@pytest.mark.asyncio
async def test_delete_capsule(client, clean_test_db):
    await register(client, OWNER)
    diary = await make_diary(client)
    created = (
        await client.post(
            "/api/v1/capsules",
            json={
                "diary_id": diary["id"],
                "title": "Remove",
                "content": "Gone.",
                "unlock_at": future(),
            },
        )
    ).json()

    assert (await client.delete(f"/api/v1/capsules/{created['id']}")).status_code == 204
    assert (await client.get(f"/api/v1/capsules/{created['id']}")).status_code == 404


@pytest.mark.asyncio
async def test_capsules_require_a_session(client, clean_test_db):
    client.cookies.clear()
    assert (await client.get("/api/v1/capsules")).status_code == 401


@pytest.mark.asyncio
async def test_capsule_routes_are_documented(client):
    paths = (await client.get("/openapi.json")).json()["paths"]
    assert "/api/v1/capsules" in paths
    assert "/api/v1/capsules/{capsule_id}" in paths
