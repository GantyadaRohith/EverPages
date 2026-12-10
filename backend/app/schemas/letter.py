"""Future letter schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import EmailStr, StringConstraints

from app.models.base import EverPagesBaseModel
from app.models.enums import LetterStatus
from app.schemas.common import PaginationMeta


class LetterCreate(EverPagesBaseModel):
    recipient_email: EmailStr
    subject: Annotated[str, StringConstraints(min_length=1, max_length=160)]
    body: Annotated[str, StringConstraints(min_length=1, max_length=20_000)]
    deliver_at: datetime
    diary_id: str | None = None


class LetterPublic(EverPagesBaseModel):
    id: str
    diary_id: str | None = None
    recipient_email: EmailStr
    subject: str
    body: str
    deliver_at: datetime
    status: LetterStatus
    created_at: datetime


class LetterListResponse(EverPagesBaseModel):
    data: list[LetterPublic]
    meta: PaginationMeta
