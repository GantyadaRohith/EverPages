"""Notification list, read and delete tests."""

from __future__ import annotations

from bson import ObjectId
import pytest

OWNER = {
    "email": "owner@example.com",
    "username": "owner_writer",
    "display_name": "Owner",
    "password": "owner-passphrase-2026",
}
OTHER = {
    "email": "other@example.com",
    "username": "other_writer",
    "display_name": "Other",
    "password": "other-passphrase-2026",
}


async def register(client, account):
    response = await client.post("/api/v1/auth/register", json=account)
    assert response.status_code == 201, response.text
    return response.json()["user"]


async def add_notification(db, user_id: str, title: str, link: str | None = None):
    from app.models.base import utc_now

    document = {
        "user_id": ObjectId(user_id),
        "type": "contribution",
        "title": title,
        "body": "Someone left a memory.",
        "link": link,
        "read_at": None,
        "created_at": utc_now(),
        "updated_at": utc_now(),
    }
    result = await db.notifications.insert_one(document)
    return str(result.inserted_id)


@pytest.mark.asyncio
async def test_list_count_and_mark_read(client, clean_test_db, db_manager):
    owner = await register(client, OWNER)
    first = await add_notification(db_manager.database, owner["id"], "First news")
    await add_notification(db_manager.database, owner["id"], "Second news")

    listed = await client.get("/api/v1/notifications")
    assert listed.status_code == 200
    body = listed.json()
    assert body["meta"]["total"] == 2
    assert body["unread_count"] == 2

    count = await client.get("/api/v1/notifications/unread-count")
    assert count.json()["unread_count"] == 2

    read = await client.post(f"/api/v1/notifications/{first}/read")
    assert read.status_code == 200
    assert read.json()["read_at"] is not None

    assert (await client.get("/api/v1/notifications/unread-count")).json()[
        "unread_count"
    ] == 1

    all_read = await client.post("/api/v1/notifications/read-all")
    assert all_read.json()["unread_count"] == 0


@pytest.mark.asyncio
async def test_other_user_cannot_read_or_delete(client, clean_test_db, db_manager):
    owner = await register(client, OWNER)
    notification_id = await add_notification(
        db_manager.database, owner["id"], "Private news"
    )

    await register(client, OTHER)
    assert (
        await client.post(f"/api/v1/notifications/{notification_id}/read")
    ).status_code == 404
    assert (
        await client.delete(f"/api/v1/notifications/{notification_id}")
    ).status_code == 404

    await client.post("/api/v1/auth/login", json={
        "email": OWNER["email"],
        "password": OWNER["password"],
    })
    assert (
        await client.delete(f"/api/v1/notifications/{notification_id}")
    ).status_code == 204
    assert (
        await client.get("/api/v1/notifications")
    ).json()["meta"]["total"] == 0


@pytest.mark.asyncio
async def test_notification_routes_need_a_session(client, clean_test_db):
    client.cookies.clear()
    assert (await client.get("/api/v1/notifications")).status_code == 401
    assert (await client.get("/api/v1/notifications/unread-count")).status_code == 401
