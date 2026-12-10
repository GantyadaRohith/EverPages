"""Fixed-window rate limiting without Redis."""

from __future__ import annotations

from datetime import datetime, timezone

from app.core.exceptions import RateLimitError
from app.repositories.rate_limits import RateLimitRepository


class RateLimiter:
    """Per-bucket counters that survive restarts and work across instances."""

    def __init__(self, repository: RateLimitRepository) -> None:
        self._repository = repository

    @staticmethod
    def _window_key(bucket: str, identifier: str, window_seconds: int) -> tuple[str, int]:
        now = int(datetime.now(timezone.utc).timestamp())
        start = now - (now % window_seconds)
        return f"{bucket}:{identifier}:{start}", start

    async def consume(
        self,
        bucket: str,
        identifier: str,
        *,
        limit: int,
        window_seconds: int,
        message: str | None = None,
    ) -> int:
        """Count one request. Raise 429 when the window limit is passed."""
        key, start = self._window_key(bucket, identifier, window_seconds)
        count = await self._repository.increment(key, window_seconds)
        if count > limit:
            retry_after = max(1, start + window_seconds - int(datetime.now(timezone.utc).timestamp()))
            raise RateLimitError(message, retry_after=retry_after)
        return count

    async def peek(
        self, bucket: str, identifier: str, *, window_seconds: int
    ) -> int:
        """Read the current count without adding one."""
        key, _ = self._window_key(bucket, identifier, window_seconds)
        record = await self._repository.find_one({"key": key})
        return record.count if record else 0

    async def ensure_below(
        self,
        bucket: str,
        identifier: str,
        *,
        limit: int,
        window_seconds: int,
        message: str | None = None,
    ) -> None:
        """Raise 429 when the bucket is already at or above the limit."""
        count = await self.peek(bucket, identifier, window_seconds=window_seconds)
        if count >= limit:
            now = int(datetime.now(timezone.utc).timestamp())
            start = now - (now % window_seconds)
            raise RateLimitError(
                message, retry_after=max(1, start + window_seconds - now)
            )

    async def record_failure(
        self, bucket: str, identifier: str, *, window_seconds: int
    ) -> int:
        key, _ = self._window_key(bucket, identifier, window_seconds)
        return await self._repository.increment(key, window_seconds)

    async def reset(self, bucket: str, identifier: str, *, window_seconds: int) -> None:
        key, _ = self._window_key(bucket, identifier, window_seconds)
        await self._repository.delete_key(key)
