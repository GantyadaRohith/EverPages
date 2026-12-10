"""Shared API dependencies."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from app.core.config import settings
from app.core.exceptions import AuthenticationError
from app.core.logging import user_id_ctx
from app.database.collections import CollectionName
from app.database.manager import DatabaseManager
from app.models.documents import User
from app.repositories.auth import SessionRepository, VerificationTokenRepository
from app.repositories.capsules import CapsuleRepository
from app.repositories.contribution_meta import ContributionMetaRepository
from app.repositories.contributions import ContributionRepository
from app.repositories.diaries import DiaryRepository
from app.repositories.letters import LetterRepository
from app.repositories.notifications import NotificationRepository
from app.repositories.rate_limits import RateLimitRepository
from app.repositories.users import UserRepository
from app.services.account_mailer import AccountMailer
from app.services.auth_service import AuthService
from app.services.capsule_service import CapsuleService
from app.services.contribution_service import ContributionService
from app.services.diary_service import DiaryService
from app.services.email_service import SmtpEmailSender
from app.services.letter_service import LetterService
from app.services.notification_service import NotificationService
from app.services.public_service import PublicDiaryService
from app.services.rate_limit_service import RateLimiter


def get_database_manager(request: Request) -> DatabaseManager:
    """Return the app-wide DatabaseManager created during lifespan startup."""
    manager = getattr(request.app.state, "db_manager", None)
    if manager is None:  # pragma: no cover - only before startup or in tests
        raise RuntimeError("Database manager is not available.")
    return manager


DatabaseManagerDep = Annotated[DatabaseManager, Depends(get_database_manager)]


def get_auth_service(manager: DatabaseManagerDep) -> AuthService:
    """Build the auth service with repositories bound to the live database."""
    return AuthService(
        users=UserRepository(manager.collection(CollectionName.USERS)),
        sessions=SessionRepository(manager.collection(CollectionName.SESSIONS)),
        tokens=VerificationTokenRepository(
            manager.collection(CollectionName.VERIFICATION_TOKENS)
        ),
    )


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


def get_account_mailer() -> AccountMailer:
    sender = SmtpEmailSender(settings) if settings.email_configured else None
    return AccountMailer(sender, settings.frontend_base_url)


AccountMailerDep = Annotated[AccountMailer, Depends(get_account_mailer)]


def get_diary_service(manager: DatabaseManagerDep) -> DiaryService:
    return DiaryService(
        diaries=DiaryRepository(manager.collection(CollectionName.DIARIES)),
        contributions=ContributionRepository(
            manager.collection(CollectionName.CONTRIBUTIONS)
        ),
    )


def get_contribution_service(manager: DatabaseManagerDep) -> ContributionService:
    return ContributionService(
        diaries=DiaryRepository(manager.collection(CollectionName.DIARIES)),
        contributions=ContributionRepository(
            manager.collection(CollectionName.CONTRIBUTIONS)
        ),
    )


DiaryServiceDep = Annotated[DiaryService, Depends(get_diary_service)]
ContributionServiceDep = Annotated[
    ContributionService, Depends(get_contribution_service)
]


def get_capsule_service(manager: DatabaseManagerDep) -> CapsuleService:
    return CapsuleService(CapsuleRepository(manager.collection(CollectionName.TIME_CAPSULES)))


def get_letter_service(manager: DatabaseManagerDep) -> LetterService:
    return LetterService(
        letters=LetterRepository(manager.collection(CollectionName.FUTURE_LETTERS)),
        diaries=DiaryRepository(manager.collection(CollectionName.DIARIES)),
    )


CapsuleServiceDep = Annotated[CapsuleService, Depends(get_capsule_service)]
LetterServiceDep = Annotated[LetterService, Depends(get_letter_service)]


def get_notification_service(manager: DatabaseManagerDep) -> NotificationService:
    return NotificationService(
        NotificationRepository(manager.collection(CollectionName.NOTIFICATIONS))
    )


NotificationServiceDep = Annotated[
    NotificationService, Depends(get_notification_service)
]


def get_rate_limiter(manager: DatabaseManagerDep) -> RateLimiter:
    return RateLimiter(
        RateLimitRepository(manager.collection(CollectionName.RATE_LIMITS))
    )


RateLimiterDep = Annotated[RateLimiter, Depends(get_rate_limiter)]


def get_public_diary_service(manager: DatabaseManagerDep) -> PublicDiaryService:
    return PublicDiaryService(
        diaries=DiaryRepository(manager.collection(CollectionName.DIARIES)),
        contributions=ContributionRepository(
            manager.collection(CollectionName.CONTRIBUTIONS)
        ),
        meta=ContributionMetaRepository(
            manager.collection(CollectionName.CONTRIBUTION_META)
        ),
        users=UserRepository(manager.collection(CollectionName.USERS)),
        notifications=NotificationRepository(
            manager.collection(CollectionName.NOTIFICATIONS)
        ),
        limiter=get_rate_limiter(manager),
    )


PublicDiaryServiceDep = Annotated[
    PublicDiaryService, Depends(get_public_diary_service)
]


async def get_current_user(
    request: Request, auth: AuthServiceDep
) -> User:
    """Resolve the HTTP-only session cookie to a user, or raise 401."""
    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        raise AuthenticationError("You must sign in to continue.")

    session = await auth.resolve_session(token)
    if session is None:
        raise AuthenticationError("Your session has expired. Please sign in again.")

    user = await auth.get_user(session.user_id)
    if user is None or not user.is_active:
        raise AuthenticationError("This account is not available.")

    user_id_ctx.set(str(user.id))
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]
