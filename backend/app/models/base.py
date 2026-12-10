"""Base document model shared by every MongoDB collection."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator
from pydantic_core import core_schema


def utc_now() -> datetime:
    """Timezone-aware current UTC time. Always use this for timestamps."""
    return datetime.now(timezone.utc)


def ensure_utc(value: datetime) -> datetime:
    """Coerce a datetime to an aware UTC datetime."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class PyObjectId(ObjectId):
    """A BSON ObjectId with a Pydantic v2 core schema.

    Values stay ``ObjectId`` in Python and serialise to ``str`` in JSON.
    """

    @classmethod
    def _validate(cls, value: Any) -> ObjectId:
        if isinstance(value, ObjectId):
            return value
        if isinstance(value, str) and ObjectId.is_valid(value):
            return ObjectId(value)
        raise ValueError("Invalid ObjectId.")

    @classmethod
    def __get_pydantic_core_schema__(
        cls, _source_type: Any, _handler: Any
    ) -> core_schema.CoreSchema:
        return core_schema.no_info_plain_validator_function(
            cls._validate,
            serialization=core_schema.plain_serializer_function_ser_schema(
                lambda value: str(value), when_used="json"
            ),
            json_schema_input_schema=core_schema.str_schema(),
        )


class EverPagesBaseModel(BaseModel):
    """Pydantic v2 base with consistent serialisation rules."""

    model_config = ConfigDict(
        populate_by_name=True,
        str_strip_whitespace=True,
        use_enum_values=True,
        extra="ignore",
    )


class DocumentModel(EverPagesBaseModel):
    """Base for documents stored in MongoDB."""

    id: PyObjectId | None = Field(default=None, alias="_id")

    @field_serializer("id")
    def _serialise_object_id(self, value: ObjectId | None) -> str | None:
        return str(value) if value is not None else None

    def to_document(self) -> dict[str, Any]:
        """Convert to a MongoDB-ready dict with ``_id`` as the primary key."""
        return self.model_dump(by_alias=True, exclude_none=True, mode="python")


class TimestampedDocument(DocumentModel):
    """Document with creation and update timestamps (UTC)."""

    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    @field_validator("created_at", "updated_at")
    @classmethod
    def _coerce_utc(cls, value: datetime) -> datetime:
        return ensure_utc(value)
