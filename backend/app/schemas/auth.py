"""Request and response schemas for authentication."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import EmailStr, Field, StringConstraints

from app.models.base import EverPagesBaseModel

Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]
Username = Annotated[
    str, StringConstraints(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9_]+$")
]


class RegisterRequest(EverPagesBaseModel):
    email: EmailStr
    username: Username
    display_name: Annotated[str, StringConstraints(min_length=1, max_length=60)]
    password: Password


class LoginRequest(EverPagesBaseModel):
    email: EmailStr
    password: Password


class VerifyEmailRequest(EverPagesBaseModel):
    token: Annotated[str, StringConstraints(min_length=16, max_length=256)]


class PasswordResetRequest(EverPagesBaseModel):
    email: EmailStr


class PasswordResetConfirm(EverPagesBaseModel):
    token: Annotated[str, StringConstraints(min_length=16, max_length=256)]
    new_password: Password


class UserPublic(EverPagesBaseModel):
    """Safe user representation. Never contains the password hash."""

    id: str
    email: EmailStr
    username: str
    display_name: str
    avatar_url: str | None = None
    bio: str | None = None
    is_verified: bool
    created_at: datetime


class AuthSessionResponse(EverPagesBaseModel):
    user: UserPublic
    session_expires_at: datetime


class MessageResponse(EverPagesBaseModel):
    message: str
