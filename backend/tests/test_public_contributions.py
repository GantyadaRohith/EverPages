"""Guest contribution flow, abuse limits and metadata separation."""

from __future__ import annotations

import importlib.util
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app.core.security import sign_payload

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
FORBIDDEN_KEYS = {
    "ip_hmac",
    "user_agent_hmac",
    "contribution_meta",
    "password_hash",
    "owner_email",
    "author_id",
    "email",
    "ip_address",
    "user_agent",
}


async def register(client, account):
    response = await client.post("/api/v1/auth/register", json=account)
    assert response.status_code == 201, response.text
    return response.json()["user"]


async def sign_in(client, account=OWNER):
    client.cookies.clear()
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": account["email"], "password": account["password"]},
    )
    assert response.status_code == 200, response.text
    return response.json()["user"]


async def create_diary(client, **overrides):
    payload = {"title": "Summer of 2026", "privacy": "public", **overrides}
    response = await client.post("/api/v1/diaries", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def form_token(slug: str, *, age_seconds: int = 10) -> str:
    return sign_payload(
        {
            "kind": "guest_form",
            "slug": slug,
            "iat": int(time.time()) - age_seconds,
        },
        "guest_form",
    )


def submission(slug: str, **overrides):
    payload = {
        "contributor_name": "Sam",
        "relationship": "friend",
        "message_title": "The last day of term",
        "message_content": "You always made the last day of term feel like the first.",
        "signature": "Sam",
        "displayed_anonymously": False,
        "form_token": form_token(slug),
    }
    payload.update(overrides)
    return payload


def walk_keys(value):
    if isinstance(value, dict):
        for key, child in value.items():
            yield key
            yield from walk_keys(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk_keys(child)


async def submit(client, slug, **overrides):
    return await client.post(
        f"/api/v1/public/diaries/{slug}/contributions", json=submission(slug, **overrides)
    )


@pytest.mark.asyncio
async def test_guest_submits_without_a_cookie_and_owner_is_notified(
    client, clean_test_db, db_manager
):
    await register(client, OWNER)
    diary = await create_diary(client)
    client.cookies.clear()

    response = await submit(client, diary["slug"])
    assert response.status_code == 201, response.text
    assert response.json() == {"status": "received", "pending_approval": False}

    stored = await db_manager.database["contributions"].find_one({})
    assert stored is not None
    assert stored["author_name"] == "Sam"
    assert stored["content"].startswith("You always made")

    notifications = await db_manager.database["notifications"].count_documents({})
    assert notifications == 1
    notification = await db_manager.database["notifications"].find_one({})
    assert "You always made" not in notification["body"]


@pytest.mark.asyncio
async def test_anonymous_entry_stores_no_name_or_signature(
    client, clean_test_db, db_manager
):
    await register(client, OWNER)
    diary = await create_diary(client)
    client.cookies.clear()

    response = await submit(
        client,
        diary["slug"],
        contributor_name="Secret Person",
        signature="Secret",
        displayed_anonymously=True,
    )
    assert response.status_code == 201

    stored = await db_manager.database["contributions"].find_one({})
    assert stored.get("author_name") is None
    assert stored.get("signature") is None
    assert stored["displayed_anonymously"] is True

    await sign_in(client)
    listed = await client.get(f"/api/v1/diaries/{diary['id']}/contributions")
    entry = listed.json()["data"][0]
    assert entry["author_name"] is None
    assert entry["signature"] is None
    for key in walk_keys(listed.json()):
        assert key not in FORBIDDEN_KEYS


@pytest.mark.asyncio
async def test_diary_without_anonymous_entries_rejects_anonymous(
    client, clean_test_db
):
    await register(client, OWNER)
    diary = await create_diary(client, allow_anonymous=False)
    client.cookies.clear()

    anonymous = await submit(client, diary["slug"], displayed_anonymously=True)
    assert anonymous.status_code == 422

    nameless = await submit(client, diary["slug"], contributor_name="")
    assert nameless.status_code == 422


@pytest.mark.asyncio
async def test_private_and_unknown_slugs_share_one_404_body(client, clean_test_db):
    await register(client, OWNER)
    private = await create_diary(client, privacy="private")
    client.cookies.clear()

    missing = await client.get("/api/v1/public/diaries/does-not-exist")
    hidden = await client.get(f"/api/v1/public/diaries/{private['slug']}")

    assert missing.status_code == 404
    assert hidden.status_code == 404
    assert missing.json()["error"] == hidden.json()["error"]

    assert (
        await client.post(
            "/api/v1/public/diaries/does-not-exist/contributions",
            json=submission("does-not-exist"),
        )
    ).status_code == 404


@pytest.mark.asyncio
async def test_password_gate_and_wrong_password_limit(client, clean_test_db):
    await register(client, OWNER)
    diary = await create_diary(client)
    await client.patch(
        f"/api/v1/diaries/{diary['id']}", json={"password": "a-long-book-password"}
    )
    client.cookies.clear()

    locked = await client.get(f"/api/v1/public/diaries/{diary['slug']}")
    assert locked.status_code == 401
    assert locked.json()["error"]["details"]["title"] == diary["title"]
    assert locked.json()["error"]["details"]["requires_password"] is True

    for _ in range(5):
        wrong = await client.post(
            f"/api/v1/public/diaries/{diary['slug']}/unlock",
            json={"password": "wrong-password"},
        )
        assert wrong.status_code == 401

    blocked = await client.post(
        f"/api/v1/public/diaries/{diary['slug']}/unlock",
        json={"password": "wrong-password"},
    )
    assert blocked.status_code == 429
    assert blocked.headers["Retry-After"]


@pytest.mark.asyncio
async def test_access_token_is_scoped_to_one_slug(client, clean_test_db):
    await register(client, OWNER)
    first = await create_diary(client, title="First Book")
    second = await create_diary(client, title="Second Book")
    for diary in (first, second):
        await client.patch(
            f"/api/v1/diaries/{diary['id']}", json={"password": "a-long-book-password"}
        )
    client.cookies.clear()

    unlocked = await client.post(
        f"/api/v1/public/diaries/{first['slug']}/unlock",
        json={"password": "a-long-book-password"},
    )
    assert unlocked.status_code == 200
    assert (await client.get(f"/api/v1/public/diaries/{first['slug']}")).status_code == 200

    assert (await client.get(f"/api/v1/public/diaries/{second['slug']}")).status_code == 401

    # A submission needs the same unlock cookie as the read page.
    blocked = await submit(client, second["slug"], message_content="No key, no entry.")
    assert blocked.status_code == 401

    allowed = await submit(client, first["slug"], message_content="Unlocked words.")
    assert allowed.status_code == 201


@pytest.mark.asyncio
async def test_moderation_hides_entry_until_the_owner_approves(
    client, clean_test_db
):
    await register(client, OWNER)
    diary = await create_diary(client, moderation_enabled=True, show_entries_publicly=True)
    client.cookies.clear()

    response = await submit(client, diary["slug"])
    assert response.status_code == 201
    assert response.json()["pending_approval"] is True

    public_empty = await client.get(f"/api/v1/public/diaries/{diary['slug']}/contributions")
    assert public_empty.json()["data"] == []

    await sign_in(client)
    pending = await client.get(
        f"/api/v1/diaries/{diary['id']}/contributions", params={"pending_only": True}
    )
    entry = pending.json()["data"][0]
    assert entry["is_approved"] is False

    approved = await client.patch(
        f"/api/v1/diaries/{diary['id']}/contributions/{entry['id']}/flags",
        json={"is_approved": True},
    )
    assert approved.status_code == 200
    assert approved.json()["is_approved"] is True
    assert approved.json()["status"] == "published"

    client.cookies.clear()
    public_now = await client.get(f"/api/v1/public/diaries/{diary['slug']}/contributions")
    assert len(public_now.json()["data"]) == 1


@pytest.mark.asyncio
async def test_sealed_entry_never_leaks_content_before_unlock(
    client, clean_test_db, db_manager
):
    await register(client, OWNER)
    diary = await create_diary(client, show_entries_publicly=True)
    client.cookies.clear()

    unlock_at = datetime.now(timezone.utc) + timedelta(days=365)
    response = await submit(client, diary["slug"], unlock_at=unlock_at.isoformat())
    assert response.status_code == 201

    public_list = await client.get(f"/api/v1/public/diaries/{diary['slug']}/contributions")
    assert public_list.json()["data"] == []

    await sign_in(client)
    owner_list = await client.get(f"/api/v1/diaries/{diary['id']}/contributions")
    entry = owner_list.json()["data"][0]
    assert entry["sealed"] is True
    assert entry["content"] is None
    assert entry["title"] is None
    assert "You always made" not in owner_list.text

    await db_manager.database["contributions"].update_one(
        {}, {"$set": {"unlock_at": datetime.now(timezone.utc) - timedelta(minutes=1)}}
    )
    revealed = await client.get(f"/api/v1/diaries/{diary['id']}/contributions")
    assert revealed.json()["data"][0]["content"].startswith("You always made")


@pytest.mark.asyncio
async def test_sixth_submission_in_the_window_is_rate_limited(client, clean_test_db):
    await register(client, OWNER)
    diary = await create_diary(client)
    client.cookies.clear()

    for index in range(5):
        response = await submit(
            client, diary["slug"], message_content=f"Different memory number {index}."
        )
        assert response.status_code == 201, response.text

    blocked = await submit(client, diary["slug"], message_content="One too many.")
    assert blocked.status_code == 429
    assert blocked.headers["Retry-After"]


@pytest.mark.asyncio
async def test_honeypot_stores_nothing_and_looks_successful(
    client, clean_test_db, db_manager
):
    await register(client, OWNER)
    diary = await create_diary(client)
    client.cookies.clear()

    response = await submit(client, diary["slug"], website="https://spam.example")
    assert response.status_code == 201
    assert response.json()["status"] == "received"

    assert await db_manager.database["contributions"].count_documents({}) == 0


@pytest.mark.asyncio
async def test_too_fast_and_stale_tokens_are_rejected(client, clean_test_db):
    await register(client, OWNER)
    diary = await create_diary(client)
    client.cookies.clear()

    fast = await submit(
        client,
        diary["slug"],
        message_content="Written instantly.",
        form_token=form_token(diary["slug"], age_seconds=0),
    )
    assert fast.status_code == 422

    stale = await submit(
        client,
        diary["slug"],
        message_content="Written yesterday.",
        form_token=form_token(diary["slug"], age_seconds=25 * 3600),
    )
    assert stale.status_code == 422


@pytest.mark.asyncio
async def test_html_is_stripped_and_duplicates_are_not_stored_twice(
    client, clean_test_db, db_manager
):
    await register(client, OWNER)
    diary = await create_diary(client, show_entries_publicly=True)
    client.cookies.clear()

    payload = (
        "Hello <script>alert('x')</script> **friend** "
        "<img src=x onerror=alert(1)> this is a long enough memory."
    )
    first = await submit(
        client, diary["slug"], message_content=payload, contributor_name="<b>Sam</b>"
    )
    assert first.status_code == 201

    second = await submit(
        client, diary["slug"], message_content=payload, contributor_name="<b>Sam</b>"
    )
    assert second.status_code == 201

    assert await db_manager.database["contributions"].count_documents({}) == 1
    stored = await db_manager.database["contributions"].find_one({})
    assert "<script" not in stored["content"]
    assert "<img" not in stored["content"]
    assert "<b>" not in stored["author_name"]

    listed = await client.get(f"/api/v1/public/diaries/{diary['slug']}/contributions")
    text = listed.text
    assert "<script" not in text
    for key in walk_keys(listed.json()):
        assert key not in FORBIDDEN_KEYS


@pytest.mark.asyncio
async def test_abuse_metadata_is_hashed_and_never_returned(
    client, clean_test_db, db_manager
):
    await register(client, OWNER)
    diary = await create_diary(client)
    client.cookies.clear()

    assert (await submit(client, diary["slug"])).status_code == 201

    meta = await db_manager.database["contribution_meta"].find_one({})
    assert meta is not None
    assert meta["ip_hmac"] != "127.0.0.1"
    assert len(meta["ip_hmac"]) == 64
    assert meta["user_agent_hmac"] != "testclient"

    public_info = await client.get(f"/api/v1/public/diaries/{diary['slug']}")
    for key in walk_keys(public_info.json()):
        assert key not in FORBIDDEN_KEYS

    await sign_in(client)
    owner_list = await client.get(f"/api/v1/diaries/{diary['id']}/contributions")
    for key in walk_keys(owner_list.json()):
        assert key not in FORBIDDEN_KEYS


@pytest.mark.asyncio
async def test_owner_filters_and_management_actions(client, clean_test_db):
    await register(client, OWNER)
    diary = await create_diary(client)
    client.cookies.clear()
    await submit(client, diary["slug"], contributor_name="Alex", message_content="One memory.")
    await submit(
        client,
        diary["slug"],
        contributor_name="Bea",
        message_content="Another memory.",
        relationship="family",
        displayed_anonymously=True,
    )

    await sign_in(client)
    anonymous = await client.get(
        f"/api/v1/diaries/{diary['id']}/contributions", params={"anonymous_only": True}
    )
    assert anonymous.json()["meta"]["total"] == 1
    assert anonymous.json()["data"][0]["author_name"] is None

    search = await client.get(
        f"/api/v1/diaries/{diary['id']}/contributions", params={"q": "Alex"}
    )
    assert search.json()["meta"]["total"] == 1
    entry_id = search.json()["data"][0]["id"]

    flags = await client.patch(
        f"/api/v1/diaries/{diary['id']}/contributions/{entry_id}/flags",
        json={"is_favourite": True, "is_read": True},
    )
    assert flags.json()["is_favourite"] is True
    assert flags.json()["is_read"] is True

    archived = await client.patch(
        f"/api/v1/diaries/{diary['id']}/contributions/{entry_id}/flags",
        json={"is_archived": True},
    )
    assert archived.json()["is_archived"] is True

    favourites = await client.get(
        f"/api/v1/diaries/{diary['id']}/contributions",
        params={"favourites_only": True},
    )
    assert favourites.json()["meta"]["total"] == 1

    removed = await client.delete(
        f"/api/v1/diaries/{diary['id']}/contributions/{entry_id}"
    )
    assert removed.status_code == 204
    refreshed = await client.get(f"/api/v1/diaries/{diary['id']}")
    assert refreshed.json()["contribution_count"] == 1


@pytest.mark.asyncio
async def test_other_users_cannot_manage_contributions(client, clean_test_db):
    await register(client, OWNER)
    diary = await create_diary(client)
    client.cookies.clear()
    await submit(client, diary["slug"])

    await register(client, OTHER)
    assert (
        await client.get(f"/api/v1/diaries/{diary['id']}/contributions")
    ).status_code == 404
    assert (
        await client.delete(f"/api/v1/diaries/{diary['id']}")
    ).status_code == 404


@pytest.mark.asyncio
async def test_public_entries_require_the_owner_to_share_them(client, clean_test_db):
    await register(client, OWNER)
    diary = await create_diary(client, show_entries_publicly=False)
    client.cookies.clear()
    await submit(client, diary["slug"])

    hidden = await client.get(f"/api/v1/public/diaries/{diary['slug']}/contributions")
    assert hidden.status_code == 404


def load_migration_module():
    path = Path(__file__).resolve().parents[2] / "scripts" / "migrate_guest_contributions.py"
    spec = importlib.util.spec_from_file_location("migrate_guest_contributions", path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


@pytest.mark.asyncio
async def test_migration_is_idempotent_and_keeps_documents(client, clean_test_db, db_manager):
    module = load_migration_module()
    database = db_manager.database
    assert await module.migrate(dry_run=True) == 0
    assert await database["contributions"].count_documents({}) == 0

    from bson import ObjectId

    legacy_id = ObjectId()
    await database["contributions"].insert_one(
        {
            "_id": legacy_id,
            "diary_id": ObjectId(),
            "author_id": ObjectId(),
            "author_name": "Old Friend",
            "content": "Old words with <b>html</b>.",
            "status": "published",
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        }
    )

    assert await module.migrate(dry_run=False) == 0
    after_first = await database["contributions"].find_one({"_id": legacy_id})
    assert after_first is not None
    assert after_first["is_favourite"] is False
    assert after_first["is_approved"] is True

    assert await module.migrate(dry_run=False) == 0
    after_second = await database["contributions"].find_one({"_id": legacy_id})
    assert after_second == after_first
