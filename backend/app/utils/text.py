"""Plain-text sanitising for guest entries.

The API accepts a tiny Markdown subset: paragraphs, ``**bold**`` and
``*italic*``. Raw HTML is stripped on the server. The client renders the same
subset as React nodes, never as HTML.
"""

from __future__ import annotations

import re

_SCRIPT_BLOCK = re.compile(r"<\s*(script|style)\b[^>]*>.*?<\s*/\s*\1\s*>", re.IGNORECASE | re.DOTALL)
_HTML_TAG = re.compile(r"<[^>]*>")
_ANGLE = re.compile(r"[<>]")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def sanitize_content(value: str) -> str:
    """Remove HTML and control characters, keep plain text and Markdown."""
    text = _CONTROL.sub("", value.replace("\r\n", "\n").replace("\r", "\n"))
    text = _SCRIPT_BLOCK.sub(" ", text)
    text = _HTML_TAG.sub(" ", text)
    # A stray `<` left by malformed markup cannot open a tag either.
    text = _ANGLE.sub(" ", text)
    # Keep at most one blank line between paragraphs.
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def sanitize_short(value: str | None, limit: int) -> str | None:
    """Sanitize a name, title or signature and trim it to ``limit``."""
    if value is None:
        return None
    cleaned = sanitize_content(value)
    cleaned = " ".join(cleaned.split())
    return cleaned[:limit].strip() or None
