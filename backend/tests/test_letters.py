"""Future letter endpoint tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from bson import ObjectId

AUTHOR = {
    "email": "letter-author@example.com",
    "username": "letter_author",
    "display_name": "Letter Author",
    "password": "letter-passphrase-2026",
}
OTHER = {
    "email": "letter-other@example.com",
    "username": "letter_other",
    "display_name": "Other Reader",
    "password": "other-passphrase-2026",
}


async def register(client, account):
    response = await client.post("/api/v1/auth/register", json=account)
    assert response.status_code == 201, response.text
    return response.json()["user"]


def future(days: int = 30) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def letter_payload(**overrides):
    return {
        "recipient_email": "Friend@Example.com",
        "subject": "When the winter comes",
        "body": "I hope you are warm and well.",
        "deliver_at": future(),
        **overrides,
    }


@pytest.mark.asyncio
async def test_create_and_list_letters(client, clean_test_db, db_manager):
    await register(client, AUTHOR)

    created = await client.post("/api/v1/letters", json=letter_payload())
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["status"] == "scheduled"
    assert body["recipient_email"] == "friend@example.com"
    assert body["diary_id"] is None
    assert body["subject"] == "When the winter comes"
    assert body["body"] == "I hope you are warm and well."

    stored = await db_manager.database["future_letters"].find_one(
        {"_id": ObjectId(body["id"])}
    )
    assert stored is not None
    assert "subject" not in stored and "body" not in stored
    assert stored["subject_ciphertext"].startswith("enc:v1:")
    assert stored["body_ciphertext"].startswith("enc:v1:")
    assert "winter" not in stored["subject_ciphertext"]

    listed = await client.get("/api/v1/letters")
    assert listed.status_code == 200
    assert listed.json()["meta"]["total"] == 1
    assert listed.json()["data"][0]["subject"] == "When the winter comes"
    assert listed.json()["data"][0]["body"] == "I hope you are warm and well."


@pytest.mark.asyncio
async def test_legacy_plaintext_letter_still_reads(client, clean_test_db, db_manager):
    author = await register(client, AUTHOR)
    now = datetime.now(timezone.utc)
    inserted = await db_manager.database["future_letters"].insert_one(
        {
            "author_id": ObjectId(author["id"]),
            "diary_id": None,
            "recipient_email": "friend@example.com",
            "subject": "Old plaintext subject",
            "body": "Written before encryption existed.",
            "deliver_at": now + timedelta(days=30),
            "status": "scheduled",
            "created_at": now - timedelta(days=30),
            "updated_at": now - timedelta(days=30),
        }
    )

    response = await client.get(f"/api/v1/letters/{inserted.inserted_id}")

    assert response.status_code == 200, response.text
    assert response.json()["subject"] == "Old plaintext subject"
    assert response.json()["body"] == "Written before encryption existed."


@pytest.mark.asyncio
async def test_past_delivery_date_is_rejected(client, clean_test_db):
    await register(client, AUTHOR)
    response = await client.post(
        "/api/v1/letters",
        json=letter_payload(
            deliver_at=(datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        ),
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


@pytest.mark.asyncio
async def test_letter_can_reference_your_diary(client, clean_test_db):
    await register(client, AUTHOR)
    diary = (
        await client.post("/api/v1/diaries", json={"title": "Letters home"})
    ).json()

    created = await client.post(
        "/api/v1/letters", json=letter_payload(diary_id=diary["id"])
    )
    assert created.status_code == 201
    assert created.json()["diary_id"] == diary["id"]

    await register(client, OTHER)
    foreign = await client.post(
        "/api/v1/letters", json=letter_payload(diary_id=diary["id"])
    )
    assert foreign.status_code == 404


@pytest.mark.asyncio
async def test_letters_are_private_to_the_author(client, clean_test_db):
    await register(client, AUTHOR)
    created = (await client.post("/api/v1/letters", json=letter_payload())).json()

    await register(client, OTHER)
    assert (await client.get(f"/api/v1/letters/{created['id']}")).status_code == 404
    assert (await client.get("/api/v1/letters")).json()["meta"]["total"] == 0


@pytest.mark.asyncio
async def test_cancel_and_delete(client, clean_test_db):
    await register(client, AUTHOR)
    created = (await client.post("/api/v1/letters", json=letter_payload())).json()

    cancelled = await client.post(f"/api/v1/letters/{created['id']}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    assert (await client.delete(f"/api/v1/letters/{created['id']}")).status_code == 204
    assert (await client.get(f"/api/v1/letters/{created['id']}")).status_code == 404


@pytest.mark.asyncio
async def test_letters_require_a_session(client, clean_test_db):
    client.cookies.clear()
    assert (await client.get("/api/v1/letters")).status_code == 401
    assert (await client.post("/api/v1/letters", json=letter_payload())).status_code == 401


@pytest.mark.asyncio
async def test_letter_routes_are_documented(client):
    paths = (await client.get("/openapi.json")).json()["paths"]
    assert "/api/v1/letters" in paths
    assert "/api/v1/letters/{letter_id}/cancel" in paths
