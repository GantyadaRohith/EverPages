from __future__ import annotations

import asyncio
import logging
import random
import urllib.request
from datetime import datetime, timezone
from typing import Any, Callable

logger = logging.getLogger("everpages.heartbeat")

COLLECTION = "system_heartbeat"


def _ping(url: str, timeout: float = 15.0) -> int:
    req = urllib.request.Request(url, headers={"User-Agent": "everpages-heartbeat"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status


class Heartbeat:
    """Keeps MongoDB active and (on Render) keeps the web service awake."""

    def __init__(
        self,
        get_db: Callable[[], Any],
        interval_seconds: int = 600,
        self_url: str | None = None,
    ) -> None:
        self._get_db = get_db
        self._interval = max(120, interval_seconds)
        self._self_url = self_url.rstrip("/") + "/api/v1/health" if self_url else None
        self._task: asyncio.Task | None = None

    async def beat_once(self) -> None:
        # One document, updated in place. Never touches real data.
        try:
            await self._get_db()[COLLECTION].update_one(
                {"_id": "heartbeat"},
                {"$set": {"last_beat_at": datetime.now(timezone.utc)}, "$inc": {"beats": 1}},
                upsert=True,
            )
        except Exception:
            logger.warning("heartbeat: database write failed", exc_info=True)

        if self._self_url:
            try:
                status = await asyncio.to_thread(_ping, self._self_url)
                logger.info("heartbeat ok", extra={"ping_status": status})
            except Exception:
                logger.warning("heartbeat: self ping failed", exc_info=True)

    async def _run(self) -> None:
        await asyncio.sleep(30)  # let startup finish
        while True:
            await self.beat_once()
            await asyncio.sleep(self._interval + random.uniform(-30, 30))

    def start(self) -> None:
        if self._task is None:
            self._task = asyncio.create_task(self._run(), name="everpages-heartbeat")

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None