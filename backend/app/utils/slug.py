"""URL slug helpers."""

from __future__ import annotations

import re
import secrets

_NON_ALNUM = re.compile(r"[^a-z0-9]+")
MAX_SLUG_LENGTH = 80


def slugify(value: str, *, fallback: str = "diary") -> str:
    """Turn a title into a short, lower-case URL slug."""
    slug = _NON_ALNUM.sub("-", value.strip().lower()).strip("-")
    slug = slug[:MAX_SLUG_LENGTH].strip("-")
    return slug or fallback


def slug_with_suffix(slug: str) -> str:
    """Add a short random suffix when a slug is already taken."""
    return f"{slug[:MAX_SLUG_LENGTH - 5]}-{secrets.token_hex(2)}"
