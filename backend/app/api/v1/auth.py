"""Authentication endpoints using HTTP-only cookie sessions."""

from __future__ import annotations

import logging

from fastapi import APIRouter, BackgroundTasks, Request, Response, status

from app.api.deps import (
    AccountMailerDep,
    AuthServiceDep,
    CurrentUserDep,
    RateLimiterDep,
)
from app.core.config import settings
from app.core.exceptions import AuthenticationError, ValidationError
from app.models.documents import User
from app.models.enums import TokenPurpose
from app.schemas.auth import (
    AuthSessionResponse,
    LoginRequest,
    MessageResponse,
    PasswordResetConfirm,
    PasswordResetRequest,
    RegisterRequest,
    UserPublic,
    VerifyEmailRequest,
)
from app.services.account_mailer import AccountMailer
from app.services.auth_service import (
    AuthService,
    clear_session_cookie_settings,
    session_cookie_settings,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
logger = logging.getLogger(__name__)


def to_public_user(user: User) -> UserPublic:
    """Map a storage document to the safe response model."""
    return UserPublic(
        id=str(user.id),
        email=str(user.email),
        username=user.username,
        display_name=user.display_name,
        avatar_url=user.avatar_url,
        bio=user.bio,
        is_verified=user.is_verified,
        created_at=user.created_at,
    )


def _client_hints(request: Request) -> tuple[str | None, str | None]:
    user_agent = request.headers.get("user-agent")
    ip_address = request.client.host if request.client else None
    return user_agent, ip_address


def _log_token_in_development(raw_token: str, purpose: str) -> None:
    """Print the token only in development and test. Never in production."""
    if settings.app_env in ("development", "test"):
        logger.warning(
            "development token issued (no email provider configured)",
            extra={"purpose": purpose, "token": raw_token},
        )


def _request_ip(request: Request) -> str:
    from app.utils.request import client_ip

    return client_ip(request, settings.trusted_proxy_hops)


async def _deliver_verification(
    mailer: AccountMailer, user: User, token: str
) -> None:
    """Send the welcome email after the response, never in the request path."""
    try:
        await mailer.send_verification(user, token)
    except Exception:  # pragma: no cover - the mailer already logs failures
        logger.exception("verification email task failed")


async def _deliver_password_reset(
    auth: AuthService, mailer: AccountMailer, email: str
) -> None:
    """Look up the account and send the link after the response.

    The request path is the same for known and unknown emails, so response
    time does not reveal whether an account exists.
    """
    try:
        user = await auth.find_user_by_email(email)
        if user is None or not user.is_active:
            return
        raw_token = await auth.issue_verification_token(
            user, TokenPurpose.PASSWORD_RESET
        )
        await mailer.send_password_reset(user, raw_token)
        _log_token_in_development(raw_token, "password_reset")
    except Exception:
        logger.exception("password reset email task failed")


async def _start_session(
    response: Response, auth: AuthServiceDep, user: User, request: Request
) -> AuthSessionResponse:
    user_agent, ip_address = _client_hints(request)
    raw_token, session = await auth.create_session(
        user, user_agent=user_agent, ip_address=ip_address
    )
    response.set_cookie(value=raw_token, **session_cookie_settings())
    return AuthSessionResponse(
        user=to_public_user(user), session_expires_at=session.expires_at
    )


@router.post(
    "/register",
    response_model=AuthSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create an account and start a session",
)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    auth: AuthServiceDep,
    limiter: RateLimiterDep,
    mailer: AccountMailerDep,
) -> AuthSessionResponse:
    await limiter.consume(
        "register:ip",
        _request_ip(request),
        limit=settings.rate_limit_register_per_hour,
        window_seconds=3600,
        message="Too many accounts from this connection. Please try later.",
    )
    user = await auth.create_user(
        email=payload.email,
        username=payload.username,
        display_name=payload.display_name,
        password=payload.password,
    )
    raw_token = await auth.issue_verification_token(
        user, TokenPurpose.EMAIL_VERIFICATION
    )
    _log_token_in_development(raw_token, "email_verification")
    background_tasks.add_task(_deliver_verification, mailer, user, raw_token)
    return await _start_session(response, auth, user, request)


@router.post(
    "/login",
    response_model=AuthSessionResponse,
    summary="Sign in and receive an HTTP-only session cookie",
)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    auth: AuthServiceDep,
    limiter: RateLimiterDep,
) -> AuthSessionResponse:
    email = payload.email.strip().lower()
    ip = _request_ip(request)
    await limiter.ensure_below(
        "login:ip",
        ip,
        limit=settings.rate_limit_login_failures,
        window_seconds=900,
        message="Too many sign-in attempts. Please wait a few minutes.",
    )
    await limiter.ensure_below(
        "login:email",
        email,
        limit=settings.rate_limit_login_failures,
        window_seconds=900,
        message="Too many sign-in attempts. Please wait a few minutes.",
    )
    try:
        user = await auth.authenticate(payload.email, payload.password)
    except AuthenticationError:
        await limiter.record_failure("login:ip", ip, window_seconds=900)
        await limiter.record_failure("login:email", email, window_seconds=900)
        raise
    await limiter.reset("login:ip", ip, window_seconds=900)
    await limiter.reset("login:email", email, window_seconds=900)
    await auth.record_login(user)
    return await _start_session(response, auth, user, request)


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Revoke the session and clear the cookie",
)
async def logout(
    request: Request, response: Response, auth: AuthServiceDep
) -> MessageResponse:
    token = request.cookies.get(settings.session_cookie_name)
    if token:
        await auth.revoke_session(token)
    response.delete_cookie(**clear_session_cookie_settings())
    return MessageResponse(message="You are signed out.")


@router.get(
    "/me",
    response_model=UserPublic,
    summary="Return the signed-in user",
    responses={401: {"description": "No valid session cookie"}},
)
async def read_current_user(user: CurrentUserDep) -> UserPublic:
    return to_public_user(user)


@router.post(
    "/verify-email",
    response_model=MessageResponse,
    summary="Verify an email address with a one-time token",
)
async def verify_email(
    payload: VerifyEmailRequest, auth: AuthServiceDep
) -> MessageResponse:
    token = await auth.consume_verification_token(
        payload.token, TokenPurpose.EMAIL_VERIFICATION
    )
    if token is None:
        raise ValidationError("This verification link is invalid or has expired.")

    user = await auth.get_user(token.user_id)
    if user is None:
        raise ValidationError("This verification link is no longer valid.")
    await auth.mark_email_verified(user)
    return MessageResponse(message="Your email address is verified.")


@router.post(
    "/password-reset/request",
    response_model=MessageResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Request a password reset token",
)
async def request_password_reset(
    payload: PasswordResetRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: AuthServiceDep,
    limiter: RateLimiterDep,
    mailer: AccountMailerDep,
) -> MessageResponse:
    # Always the same answer, so callers cannot probe which emails exist.
    message = "If that email has an account, a reset link is on its way."
    email = payload.email.strip().lower()
    await limiter.consume(
        "reset:ip",
        _request_ip(request),
        limit=settings.rate_limit_password_reset_per_hour,
        window_seconds=3600,
        message="Too many reset requests. Please try later.",
    )
    await limiter.consume(
        "reset:email",
        email,
        limit=settings.rate_limit_password_reset_per_hour,
        window_seconds=3600,
        message="Too many reset requests. Please try later.",
    )
    # Account lookup, token creation and SMTP all happen after the response.
    background_tasks.add_task(_deliver_password_reset, auth, mailer, email)
    return MessageResponse(message=message)


@router.post(
    "/password-reset/confirm",
    response_model=MessageResponse,
    summary="Set a new password with a reset token",
)
async def confirm_password_reset(
    payload: PasswordResetConfirm, response: Response, auth: AuthServiceDep
) -> MessageResponse:
    token = await auth.consume_verification_token(
        payload.token, TokenPurpose.PASSWORD_RESET
    )
    if token is None:
        raise ValidationError("This reset link is invalid or has expired.")

    user = await auth.get_user(token.user_id)
    if user is None or not user.is_active:
        raise AuthenticationError("This account is not available.")

    await auth.change_password(user, payload.new_password)
    response.delete_cookie(**clear_session_cookie_settings())
    return MessageResponse(
        message="Your password is updated. Please sign in again."
    )
