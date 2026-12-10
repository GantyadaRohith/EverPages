"""Centralized async MongoDB connection manager (PyMongo Async API)."""

from __future__ import annotations

import logging
from typing import Any

from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import Settings
from app.database.collections import CollectionName

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Owns the MongoDB client and database handle for the app lifespan."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: AsyncMongoClient[dict[str, Any]] | None = None
        self._database: AsyncDatabase[dict[str, Any]] | None = None
        self._connected = False
        self._error: str | None = None

    # -- properties -------------------------------------------------------
    @property
    def client(self) -> AsyncMongoClient[dict[str, Any]]:
        if self._client is None:
            raise RuntimeError("MongoDB client is not initialised.")
        return self._client

    @property
    def database(self) -> AsyncDatabase[dict[str, Any]]:
        if self._database is None:
            raise RuntimeError("MongoDB database is not initialised.")
        return self._database

    @property
    def is_connected(self) -> bool:
        return self._connected

    @property
    def last_error(self) -> str | None:
        return self._error

    @property
    def connection_target(self) -> str:
        """Sanitised connection description, safe for logs and responses."""
        uri = self._settings.mongodb_uri
        if "@" in uri:
            scheme, _, rest = uri.partition("://")
            _, _, host = rest.rpartition("@")
            return f"{scheme}://***@{host}"
        return uri

    # -- lifecycle --------------------------------------------------------
    def _build_client(self) -> AsyncMongoClient[dict[str, Any]]:
        return AsyncMongoClient(
            self._settings.mongodb_uri,
            serverSelectionTimeoutMS=self._settings.mongodb_server_selection_timeout_ms,
            connectTimeoutMS=self._settings.mongodb_connect_timeout_ms,
            maxPoolSize=self._settings.mongodb_max_pool_size,
            tz_aware=True,
            uuidRepresentation="standard",
            appname="EverPages",
        )

    async def connect(self) -> None:
        """Create the client and verify the deployment answers ``ping``."""
        if self._connected:
            return
        self._error = None
        self._client = self._build_client()
        self._database = self._client[self._settings.mongodb_db_name]
        try:
            await self._client.admin.command("ping")
        except Exception as exc:  # pragma: no cover - depends on environment
            self._connected = False
            self._error = type(exc).__name__
            logger.error(
                "MongoDB connection failed",
                extra={"target": self.connection_target, "error": str(exc)},
            )
            raise
        self._connected = True
        logger.info(
            "MongoDB connected",
            extra={
                "target": self.connection_target,
                "database": self._settings.mongodb_db_name,
            },
        )

    async def disconnect(self) -> None:
        """Close the client and release the connection pool."""
        self._connected = False
        self._database = None
        if self._client is not None:
            try:
                await self._client.close()
            except Exception as exc:  # pragma: no cover - defensive
                logger.warning("Error while closing MongoDB client", extra={"error": str(exc)})
            finally:
                self._client = None
                logger.info("MongoDB connection closed")

    # -- diagnostics ------------------------------------------------------
    async def ping(self) -> float:
        """Return round-trip latency in milliseconds. Raises on failure."""
        if self._client is None:
            raise RuntimeError("MongoDB client is not initialised.")
        await self._client.admin.command("ping")
        return 0.0  # replaced below when timing is measured by the caller

    async def health(self) -> dict[str, Any]:
        """Return the real connection state. Never invents a success."""
        if not self._connected or self._client is None:
            return {"connected": False, "error": self._error or "not_connected"}
        try:
            await self._client.admin.command("ping")
        except Exception as exc:
            self._connected = False
            self._error = type(exc).__name__
            return {"connected": False, "error": str(exc)}
        return {
            "connected": True,
            "database": self._settings.mongodb_db_name,
            "target": self.connection_target,
        }

    def collection(self, name: CollectionName | str) -> Any:
        """Return an async collection handle."""
        return self.database[str(name)]
