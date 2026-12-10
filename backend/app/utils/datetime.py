"""Small, dependency-free helpers shared across the backend."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from bson import ObjectId


def utc_now() -> datetime:
    """Timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


def utc_in(seconds: int = 0, *, days: int = 0, hours: int = 0) -> datetime:
    """UTC timestamp ``days``/``hours``/``seconds`` from now."""
    return utc_now() + timedelta(days=days, hours=hours, seconds=seconds)


def to_object_id(value: str | ObjectId) -> ObjectId:
    """Convert a string to ObjectId, raising ValueError when invalid."""
    if isinstance(value, ObjectId):
        return value
    if not ObjectId.is_valid(value):
        raise ValueError(f"Invalid ObjectId: {value!r}")
    return ObjectId(value)


def safe_object_id(value: Any) -> ObjectId | None:
    """Return an ObjectId or None without raising."""
    if isinstance(value, ObjectId):
        return value
    if isinstance(value, str) and ObjectId.is_valid(value):
        return ObjectId(value)
    return None


def iso_utc(value: datetime) -> str:
    """Format a datetime as an ISO-8601 UTC string."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat()
