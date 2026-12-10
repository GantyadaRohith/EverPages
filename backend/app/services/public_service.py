"""Public guest flow: door, unlock, submission and public reading."""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone

import httpx

from app.core.config import settings
from app.core.exceptions import (
    AppError,
    NotFoundError,
    ValidationError,
    AuthenticationError,
)
from app.core.security import (
    hmac_hex,
    make_form_token,
    make_public_access_token,
    read_form_token,
    verify_password,
    verify_public_access_token,
)
from app.models.documents import Contribution, ContributionMeta, Diary, Notification
from app.models.enums import ContributionStatus, DiaryStatus, NotificationType, Privacy
from app.repositories.contribution_meta import ContributionMetaRepository
from app.repositories.contributions import ContributionRepository
from app.repositories.diaries import DiaryRepository
from app.repositories.notifications import NotificationRepository
from app.repositories.users import UserRepository
from app.schemas.public import PublicContributionSubmit, PublicDiaryInfo
from app.services.rate_limit_service import RateLimiter
from app.utils.text import sanitize_content, sanitize_short

BOOK_ACCESS_COOKIE = "everpages_book_access"
MIN_FILL_SECONDS = 3
MAX_FILL_SECONDS = 24 * 60 * 60
MAX_UNLOCK_YEARS = 20
PUBLIC_PAGE_SIZE = 20


class PasswordRequiredError(AppError):
    status_code = 401
    code = "password_required"
    message = "This diary needs a password."


class PublicDiaryService:
    def __init__(
        self,
        diaries: DiaryRepository,
        contributions: ContributionRepository,
        meta: ContributionMetaRepository,
        users: UserRepository,
        notifications: NotificationRepository,
        limiter: RateLimiter,
    ) -> None:
        self._diaries = diaries
        self._contributions = contributions
        self._meta = meta
        self._users = users
        self._notifications = notifications
        self._limiter = limiter

    # -- door -------------------------------------------------------------
    async def find_visible(self, slug: str) -> Diary:
        """Return a diary open by link, or 404 with an identical message.

        Private, archived and unknown diaries are indistinguishable.
        """
        diary = await self._diaries.find_by_slug(slug)
        if (
            diary is None
            or diary.privacy == Privacy.PRIVATE
            or diary.status != DiaryStatus.ACTIVE
        ):
            raise NotFoundError("Diary not found.")
        return diary

    async def owner_display_name(self, diary: Diary) -> str:
        owner = await self._users.find_by_id(diary.owner_id)
        return owner.display_name if owner else "A friend"

    @staticmethod
    def has_access(diary: Diary, token: str | None) -> bool:
        if not diary.requires_password:
            return True
        return verify_public_access_token(token, diary.slug)

    async def get_info(self, slug: str, token: str | None) -> tuple[PublicDiaryInfo, Diary]:
        diary = await self.find_visible(slug)
        if not self.has_access(diary, token):
            raise PasswordRequiredError(
                "This diary needs a password.",
                details={"title": diary.title, "requires_password": True},
            )
        info = PublicDiaryInfo(
            title=diary.title,
            owner_display_name=await self.owner_display_name(diary),
            introduction=diary.description,
            cover_theme=diary.cover_theme,
            allow_anonymous=diary.allow_anonymous,
            requires_password=diary.requires_password,
            show_entries_publicly=diary.show_entries_publicly,
            moderation_enabled=diary.moderation_enabled,
            form_token=make_form_token(diary.slug),
        )
        return info, diary

    async def unlock(
        self, slug: str, password: str, *, ip: str
    ) -> tuple[str, Diary]:
        diary = await self.find_visible(slug)
        if not diary.requires_password or not diary.password_hash:
            raise ValidationError("This diary is not password protected.")

        bucket = f"unlock:{ip}:{slug}"
        await self._limiter.ensure_below(
            bucket,
            "failures",
            limit=settings.rate_limit_unlock_failures,
            window_seconds=900,
            message="Too many wrong passwords. Try again in a few minutes.",
        )
        if not verify_password(password, diary.password_hash):
            await self._limiter.record_failure(bucket, "failures", window_seconds=900)
            raise AuthenticationError("That password is not correct.")
        await self._limiter.reset(bucket, "failures", window_seconds=900)
        return make_public_access_token(diary.slug), diary

    # -- submission -------------------------------------------------------
    async def submit(
        self,
        slug: str,
        payload: PublicContributionSubmit,
        *,
        ip: str,
        user_agent: str,
        access_token: str | None = None,
    ) -> tuple[bool, bool]:
        """Return ``(accepted, pending_approval)``.

        The caller turns this into the fixed 201 response. No ids or content
        are ever echoed.
        """
        diary = await self.find_visible(slug)
        if not self.has_access(diary, access_token):
            raise PasswordRequiredError(
                "This diary needs a password.",
                details={"title": diary.title, "requires_password": True},
            )

        # A filled honeypot looks successful and stores nothing.
        if payload.website:
            return True, diary.moderation_enabled

        self._check_form_token(payload.form_token, slug)
        await self._verify_turnstile(payload.turnstile_token, ip)
        if diary.id is None:
            raise NotFoundError("Diary not found.")

        ip_hmac = hmac_hex(ip, "abuse:ip")
        agent_hmac = hmac_hex(user_agent or "", "abuse:user-agent")
        diary_key = str(diary.id)

        await self._limiter.consume(
            "submit:ip:10m",
            ip_hmac,
            limit=settings.rate_limit_contribution_ip_10m,
            window_seconds=600,
            message="Too many entries from this connection. Please wait a little.",
        )
        await self._limiter.consume(
            "submit:ip:day",
            ip_hmac,
            limit=settings.rate_limit_contribution_ip_day,
            window_seconds=86_400,
            message="This connection reached its daily limit.",
        )
        await self._limiter.consume(
            "submit:diary:day",
            diary_key,
            limit=settings.rate_limit_contribution_diary_day,
            window_seconds=86_400,
            message="This book received too many entries today. Please try tomorrow.",
        )

        content = sanitize_content(payload.message_content)
        if not content:
            raise ValidationError("Please write a few words before you send them.")
        content_hash = hashlib.sha256(
            " ".join(content.lower().split()).encode("utf-8")
        ).hexdigest()
        if await self._meta.find_recent_duplicate(ip_hmac, content_hash):
            # Identical text from the same connection: accept, do not store twice.
            return True, diary.moderation_enabled

        contributor_name = sanitize_short(payload.contributor_name, 80)
        signature = sanitize_short(payload.signature, 80)
        anonymous = payload.displayed_anonymously

        if anonymous and not diary.allow_anonymous:
            raise ValidationError("This diary does not accept anonymous entries.")
        if not anonymous and not contributor_name:
            if not diary.allow_anonymous:
                raise ValidationError("Please add your name.")
            anonymous = True
        if anonymous:
            # Anonymous means the name and signature are not stored at all.
            contributor_name = None
            signature = None

        now = datetime.now(timezone.utc)
        if payload.associated_memory_date is not None:
            memory_date = payload.associated_memory_date
            if memory_date.tzinfo is None:
                memory_date = memory_date.replace(tzinfo=timezone.utc)
            if memory_date > now:
                raise ValidationError("The memory date cannot be in the future.")
        if payload.unlock_at is not None:
            unlock_at = payload.unlock_at
            if unlock_at.tzinfo is None:
                unlock_at = unlock_at.replace(tzinfo=timezone.utc)
            if unlock_at <= now:
                raise ValidationError("The unlock date must be in the future.")
            if unlock_at > now + timedelta(days=365 * MAX_UNLOCK_YEARS):
                raise ValidationError("The unlock date is too far away.")

        approved = not diary.moderation_enabled
        contribution = Contribution(
            diary_id=diary.id,
            author_id=None,
            author_name=contributor_name,
            relationship=payload.relationship,
            signature=signature,
            associated_memory_date=payload.associated_memory_date,
            displayed_anonymously=anonymous,
            unlock_at=payload.unlock_at,
            is_approved=approved,
            status=(
                ContributionStatus.PUBLISHED if approved else ContributionStatus.PENDING
            ),
            title=sanitize_short(payload.message_title, 120),
            content=content,
        )
        stored = await self._contributions.insert(contribution)
        if stored.id is not None:
            await self._meta.insert_meta(
                ContributionMeta(
                    contribution_id=stored.id,
                    ip_hmac=ip_hmac,
                    user_agent_hmac=agent_hmac,
                    content_hash=content_hash,
                )
            )
        await self._diaries.adjust_contribution_count(diary.id, 1)
        await self._notify_owner(diary, anonymous=anonymous, name=contributor_name)
        return True, not approved

    def _check_form_token(self, token: str, slug: str) -> None:
        issued = read_form_token(token, slug)
        if issued is None:
            raise ValidationError(
                "This page is out of date. Reload the book and try again."
            )
        age = (datetime.now(timezone.utc) - issued).total_seconds()
        if age < MIN_FILL_SECONDS:
            raise ValidationError("That was very quick. Please read once more and send.")
        if age > MAX_FILL_SECONDS:
            raise ValidationError("This page is out of date. Reload the book and try again.")

    async def _verify_turnstile(self, token: str | None, ip: str) -> None:
        if not settings.turnstile_secret_key:
            return
        if not token:
            raise ValidationError("Please complete the quick human check.")
        try:
            async with httpx.AsyncClient(timeout=8) as client:
                response = await client.post(
                    "https://challenges.cloudflare.com/turnstile/v0/siteverify",
                    data={
                        "secret": settings.turnstile_secret_key,
                        "response": token,
                        "remoteip": ip,
                    },
                )
                body = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ValidationError("The human check could not be verified.") from exc
        if not body.get("success"):
            raise ValidationError("The human check failed. Please try again.")

    async def _notify_owner(
        self, diary: Diary, *, anonymous: bool, name: str | None
    ) -> None:
        if diary.id is None:
            return
        who = "An anonymous friend" if anonymous else (name or "A friend")
        await self._notifications.insert(
            Notification(
                user_id=diary.owner_id,
                type=NotificationType.CONTRIBUTION,
                title=f"New words in “{diary.title}”",
                body=f"{who} left a memory. Open your book to read it.",
                link=f"/account/diaries/{diary.id}",
            )
        )

    # -- public reading ---------------------------------------------------
    async def list_public(
        self,
        slug: str,
        token: str | None,
        *,
        page: int = 1,
        per_page: int = PUBLIC_PAGE_SIZE,
    ) -> tuple[list[Contribution], int, int, int]:
        diary = await self.find_visible(slug)
        if not self.has_access(diary, token):
            raise PasswordRequiredError(
                "This diary needs a password.",
                details={"title": diary.title, "requires_password": True},
            )
        if not diary.show_entries_publicly:
            raise NotFoundError("Entries are not public for this diary.")
        if diary.id is None:
            raise NotFoundError("Diary not found.")
        safe_per_page = min(max(1, per_page), 50)
        safe_page = max(1, page)
        items = await self._contributions.list_public(
            diary.id,
            limit=safe_per_page,
            skip=(safe_page - 1) * safe_per_page,
        )
        total = await self._contributions.count_public(diary.id)
        return items, total, safe_page, safe_per_page
