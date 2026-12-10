"""Database schema, index and repository tests (need a running MongoDB)."""

from __future__ import annotations

import pytest

from app.database.collections import COLLECTION_SPECS, CollectionName
from app.database.indexes import INDEX_DEFINITIONS, init_indexes
from app.models.base import utc_now
from app.models.documents import Diary, User
from app.models.enums import Privacy
from app.repositories.users import UserRepository
from app.utils.datetime import safe_object_id, to_object_id

def test_every_required_collection_is_described():
    expected = {
        "users",
        "diaries",
        "contributions",
        "media",
        "time_capsules",
        "future_letters",
        "notifications",
        "reports",
        "sessions",
        "verification_tokens",
        "rate_limits",
        "contribution_meta",
    }
    assert {str(name) for name in CollectionName} == expected
    assert {str(name) for name in COLLECTION_SPECS} == expected
    assert {str(definition.collection) for definition in INDEX_DEFINITIONS} == expected


def test_ttl_indexes_exist_for_tokens_and_sessions():
    ttl_collections = {
        str(definition.collection)
        for definition in INDEX_DEFINITIONS
        for index in definition.indexes
        if index.expire_after_seconds is not None
    }
    assert {
        "sessions",
        "verification_tokens",
        "notifications",
        "rate_limits",
        "contribution_meta",
    } <= ttl_collections


async def test_indexes_are_created_in_mongodb(clean_test_db, db_manager):
    report = await init_indexes(db_manager.database)

    assert set(report) == {str(name) for name in CollectionName}
    stored = await db_manager.database[CollectionName.SESSIONS.value].index_information()
    assert any(info.get("expireAfterSeconds") == 0 for info in stored.values())

    users_indexes = await db_manager.database[CollectionName.USERS.value].index_information()
    assert any(info.get("unique") for info in users_indexes.values())


async def test_user_unique_email_index_is_enforced(clean_test_db, db_manager):
    repository = UserRepository(db_manager.database[CollectionName.USERS.value])
    user = User(
        email="reader@example.com",
        username="reader",
        display_name="Reader",
        password_hash="hashed",
    )
    await repository.insert(user)

    duplicate = User(
        email="reader@example.com",
        username="reader2",
        display_name="Reader Two",
        password_hash="hashed",
    )
    with pytest.raises(Exception):
        await repository.insert(duplicate)


async def test_contributions_are_referenced_not_embedded():
    from app.models.documents import Contribution

    fields = Contribution.model_fields
    assert "diary_id" in fields
    assert "author_id" in fields
    assert "author_name" in fields
    assert "is_approved" in fields
    assert "contributions" not in Diary.model_fields
    assert fields["media_ids"].annotation is not None


def test_object_id_helpers():
    raw = "65f1c2a9b1a2c3d4e5f60718"
    assert str(to_object_id(raw)) == raw
    assert safe_object_id("not-an-id") is None
    with pytest.raises(ValueError):
        to_object_id("not-an-id")


def test_timestamps_are_utc():
    assert utc_now().tzinfo is not None


async def test_repository_round_trip(clean_test_db, db_manager):
    repository = UserRepository(db_manager.database[CollectionName.USERS.value])
    user = User(
        email="Writer@Example.com",
        username="writer",
        display_name="Writer",
        password_hash="hashed",
    )
    stored = await repository.insert(user)
    assert stored.id is not None

    found = await repository.find_by_email("writer@example.com")
    assert found is not None and found.id == stored.id

    updated = await repository.update_by_id(stored.id, {"display_name": "Writer Two"})
    assert updated is not None and updated.display_name == "Writer Two"

    assert await repository.delete_by_id(stored.id) is True
    assert await repository.find_by_id(stored.id) is None


def test_diary_defaults_are_private():
    diary = Diary(owner_id=to_object_id("65f1c2a9b1a2c3d4e5f60718"), title="Memories", slug="memories")
    assert diary.privacy in (Privacy.PRIVATE, "private")
