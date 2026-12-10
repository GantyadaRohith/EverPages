"""Authentication endpoint tests (real MongoDB, isolated database)."""

from __future__ import annotations

import pytest

from app.core.config import settings
from app.database.collections import CollectionName
from app.models.enums import TokenPurpose
from app.repositories.auth import SessionRepository, VerificationTokenRepository
from app.repositories.users import UserRepository
from app.services.auth_service import AuthService

REGISTER = {
    "email": "Mira@Example.com",
    "username": "mira_writes",
    "display_name": "Mira",
    "password": "paper-and-ink-2026",
}


def auth_service(db_manager) -> AuthService:
    return AuthService(
        users=UserRepository(db_manager.collection(CollectionName.USERS)),
        sessions=SessionRepository(db_manager.collection(CollectionName.SESSIONS)),
        tokens=VerificationTokenRepository(
            db_manager.collection(CollectionName.VERIFICATION_TOKENS)
        ),
    )


@pytest.mark.asyncio
async def test_register_creates_user_and_session_cookie(client, clean_test_db, db_manager):
    response = await client.post("/api/v1/auth/register", json=REGISTER)

    assert response.status_code == 201
    body = response.json()
    assert body["user"]["email"] == "mira@example.com"
    assert body["user"]["username"] == "mira_writes"
    assert body["user"]["is_verified"] is False
    assert "password" not in response.text.lower() or "password_hash" not in response.text

    assert settings.session_cookie_name in client.cookies
    set_cookie = response.headers["set-cookie"].lower()
    assert "httponly" in set_cookie
    assert "path=/" in set_cookie
    assert "samesite=lax" in set_cookie

    stored = await db_manager.database["users"].find_one({"email": "mira@example.com"})
    assert stored is not None
    assert stored["password_hash"].startswith("$argon2id$")
    assert "password" not in stored

    session = await db_manager.database["sessions"].find_one({"user_id": stored["_id"]})
    assert session is not None
    assert len(session["token_hash"]) == 64


@pytest.mark.asyncio
async def test_register_rejects_duplicate_email(client, clean_test_db):
    first = await client.post("/api/v1/auth/register", json=REGISTER)
    assert first.status_code == 201

    second = await client.post(
        "/api/v1/auth/register",
        json={**REGISTER, "email": "MIRA@example.com", "username": "other_name"},
    )

    assert second.status_code == 409
    assert second.json()["error"]["code"] == "conflict"


@pytest.mark.asyncio
async def test_register_rejects_short_password(client, clean_test_db):
    response = await client.post(
        "/api/v1/auth/register", json={**REGISTER, "password": "short"}
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


@pytest.mark.asyncio
async def test_login_flow_and_me(client, clean_test_db):
    await client.post("/api/v1/auth/register", json=REGISTER)
    client.cookies.clear()

    wrong = await client.post(
        "/api/v1/auth/login",
        json={"email": "mira@example.com", "password": "not-the-password"},
    )
    assert wrong.status_code == 401
    assert wrong.json()["error"]["code"] == "authentication_error"

    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "mira@example.com", "password": REGISTER["password"]},
    )
    assert login.status_code == 200
    assert settings.session_cookie_name in client.cookies

    me = await client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "mira@example.com"
    assert "password_hash" not in me.json()


@pytest.mark.asyncio
async def test_me_requires_a_session(client, clean_test_db):
    client.cookies.clear()
    response = await client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_error"


@pytest.mark.asyncio
async def test_logout_revokes_session(client, clean_test_db, db_manager):
    await client.post("/api/v1/auth/register", json=REGISTER)
    assert (await client.get("/api/v1/auth/me")).status_code == 200

    logout = await client.post("/api/v1/auth/logout")
    assert logout.status_code == 200

    assert settings.session_cookie_name not in client.cookies
    assert (await client.get("/api/v1/auth/me")).status_code == 401
    assert await db_manager.database["sessions"].count_documents({}) == 0


@pytest.mark.asyncio
async def test_email_verification_flow(client, clean_test_db, db_manager):
    await client.post("/api/v1/auth/register", json=REGISTER)
    service = auth_service(db_manager)
    user = await service.find_user_by_email("mira@example.com")
    assert user is not None
    token = await service.issue_verification_token(user, TokenPurpose.EMAIL_VERIFICATION)

    bad = await client.post("/api/v1/auth/verify-email", json={"token": "x" * 40})
    assert bad.status_code == 422

    good = await client.post("/api/v1/auth/verify-email", json={"token": token})
    assert good.status_code == 200

    refreshed = await service.find_user_by_email("mira@example.com")
    assert refreshed is not None and refreshed.is_verified is True

    reused = await client.post("/api/v1/auth/verify-email", json={"token": token})
    assert reused.status_code == 422


@pytest.mark.asyncio
async def test_password_reset_flow(client, clean_test_db, db_manager):
    await client.post("/api/v1/auth/register", json=REGISTER)
    service = auth_service(db_manager)

    unknown = await client.post(
        "/api/v1/auth/password-reset/request", json={"email": "nobody@example.com"}
    )
    assert unknown.status_code == 202

    requested = await client.post(
        "/api/v1/auth/password-reset/request", json={"email": "mira@example.com"}
    )
    assert requested.status_code == 202

    user = await service.find_user_by_email("mira@example.com")
    assert user is not None
    token = await service.issue_verification_token(user, TokenPurpose.PASSWORD_RESET)

    confirmed = await client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": token, "new_password": "a-brand-new-passphrase"},
    )
    assert confirmed.status_code == 200

    # Old sessions are gone and the old password no longer works.
    assert (await client.get("/api/v1/auth/me")).status_code == 401
    old_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "mira@example.com", "password": REGISTER["password"]},
    )
    assert old_login.status_code == 401

    new_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "mira@example.com", "password": "a-brand-new-passphrase"},
    )
    assert new_login.status_code == 200


@pytest.mark.asyncio
async def test_auth_endpoints_are_documented(client):
    paths = (await client.get("/openapi.json")).json()["paths"]
    for path in [
        "/api/v1/auth/register",
        "/api/v1/auth/login",
        "/api/v1/auth/logout",
        "/api/v1/auth/me",
        "/api/v1/auth/verify-email",
        "/api/v1/auth/password-reset/request",
        "/api/v1/auth/password-reset/confirm",
    ]:
        assert path in paths
