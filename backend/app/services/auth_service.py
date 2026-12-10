"""Account, session and token services."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.core.config import settings
from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import (
    generate_session_token,
    generate_verification_token,
    hash_password,
    hash_token,
    needs_rehash,
    session_expiry,
    verify_password,
)
from app.models.documents import Session, User, VerificationToken
from app.models.enums import TokenPurpose
from app.repositories.auth import SessionRepository, VerificationTokenRepository
from app.repositories.users import UserRepository

VERIFICATION_TOKEN_TTL_HOURS = 24
PASSWORD_RESET_TTL_HOURS = 1


class AuthService:
    """Password verification and opaque session creation.

    Only hashes are stored: Argon2id for passwords, SHA-256 for tokens.
    """

    def __init__(
        self,
        users: UserRepository,
        sessions: SessionRepository,
        tokens: VerificationTokenRepository,
    ) -> None:
        self._users = users
        self._sessions = sessions
        self._tokens = tokens

    # -- accounts ---------------------------------------------------------
    async def get_user(self, user_id: Any) -> User | None:
        if user_id is None:
            return None
        return await self._users.find_by_id(user_id)

    async def find_user_by_email(self, email: str) -> User | None:
        return await self._users.find_by_email(email)

    async def authenticate(self, email: str, password: str) -> User:
        user = await self._users.find_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            # Same error for both cases: do not reveal account existence.
            raise AuthenticationError("Email or password is incorrect.")
        if not user.is_active:
            raise AuthenticationError("This account is disabled.")
        if needs_rehash(user.password_hash) and user.id is not None:
            await self._users.update_by_id(
                user.id, {"password_hash": hash_password(password)}
            )
        return user

    async def create_user(
        self, *, email: str, username: str, display_name: str, password: str
    ) -> User:
        normalised_email = email.strip().lower()
        normalised_username = username.strip().lower()
        if await self._users.find_by_email(normalised_email):
            raise ConflictError("An account with this email already exists.")
        if await self._users.find_by_username(normalised_username):
            raise ConflictError("This username is taken.")
        user = User(
            email=normalised_email,
            username=normalised_username,
            display_name=display_name.strip(),
            password_hash=hash_password(password),
        )
        return await self._users.insert(user)

    async def record_login(self, user: User) -> None:
        if user.id is not None:
            await self._users.update_by_id(
                user.id, {"last_login_at": datetime.now(timezone.utc)}
            )

    async def mark_email_verified(self, user: User) -> None:
        if user.id is not None:
            await self._users.update_by_id(user.id, {"is_verified": True})

    async def change_password(self, user: User, new_password: str) -> None:
        """Store a new hash and revoke every existing session."""
        if user.id is None:
            raise AuthenticationError("This account cannot be updated.")
        await self._users.update_by_id(
            user.id, {"password_hash": hash_password(new_password)}
        )
        await self._sessions.delete_for_user(user.id)

    # -- sessions ---------------------------------------------------------
    async def create_session(
        self,
        user: User,
        *,
        user_agent: str | None = None,
        ip_address: str | None = None,
        ttl_hours: int | None = None,
    ) -> tuple[str, Session]:
        """Return ``(raw_token, session)``. Store only the raw token in the cookie."""
        raw_token = generate_session_token()
        session = Session(
            token_hash=hash_token(raw_token),
            user_id=user.id,
            user_agent=(user_agent or "")[:512] or None,
            ip_address=ip_address,
            expires_at=session_expiry(ttl_hours),
            last_seen_at=datetime.now(timezone.utc),
        )
        stored = await self._sessions.insert(session)
        return raw_token, stored

    async def resolve_session(self, raw_token: str) -> Session | None:
        session = await self._sessions.find_by_token_hash(hash_token(raw_token))
        if session is None or session.expires_at <= datetime.now(timezone.utc):
            return None
        return session

    async def revoke_session(self, raw_token: str) -> bool:
        session = await self._sessions.find_by_token_hash(hash_token(raw_token))
        if session is None or session.id is None:
            return False
        return await self._sessions.delete_by_id(session.id)

    async def revoke_all_sessions(self, user_id: Any) -> int:
        if user_id is None:
            return 0
        return await self._sessions.delete_for_user(user_id)

    async def upgrade_hash_if_needed(self, user: User, password: str) -> None:
        if needs_rehash(user.password_hash) and user.id is not None:
            await self._users.update_by_id(
                user.id, {"password_hash": hash_password(password)}
            )

    # -- tokens -----------------------------------------------------------
    async def issue_verification_token(
        self,
        user: User,
        purpose: TokenPurpose,
        ttl_hours: int | None = None,
    ) -> str:
        """Create a single-use token and return the raw value for delivery."""
        hours = ttl_hours or (
            PASSWORD_RESET_TTL_HOURS
            if purpose == TokenPurpose.PASSWORD_RESET
            else VERIFICATION_TOKEN_TTL_HOURS
        )
        raw_token = generate_verification_token()
        token = VerificationToken(
            token_hash=hash_token(raw_token),
            user_id=user.id,
            purpose=purpose,
            expires_at=session_expiry(hours),
        )
        await self._tokens.insert(token)
        return raw_token

    async def consume_verification_token(
        self, raw_token: str, purpose: TokenPurpose
    ) -> VerificationToken | None:
        """Mark a token used and return it. Returns None when invalid."""

        token = await self._tokens.find_by_token_hash(hash_token(raw_token))
        now = datetime.now(timezone.utc)
        if token is None or token.expires_at <= now or token.used_at is not None:
            return None
        if str(token.purpose) != str(purpose) or token.id is None:
            return None
        await self._tokens.update_by_id(token.id, {"used_at": now})
        return token


def session_cookie_settings() -> dict[str, Any]:
    """Keyword arguments for ``Response.set_cookie``."""
    return {
        "key": settings.session_cookie_name,
        "httponly": True,
        "secure": settings.session_cookie_secure,
        "samesite": settings.session_cookie_samesite,
        "path": "/",
        "max_age": settings.session_ttl_hours * 3600,
        "domain": settings.session_cookie_domain,
    }


def clear_session_cookie_settings() -> dict[str, Any]:
    """Keyword arguments for ``Response.delete_cookie``."""
    return {
        "key": settings.session_cookie_name,
        "path": "/",
        "domain": settings.session_cookie_domain,
        "secure": settings.session_cookie_secure,
        "httponly": True,
        "samesite": settings.session_cookie_samesite,
    }
