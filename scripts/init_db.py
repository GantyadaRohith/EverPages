"""Create EverPages collections and indexes from the command line.

Usage (from the backend folder, with the venv active):
    python ../scripts/init_db.py
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402
from app.core.logging import setup_logging  # noqa: E402
from app.database.indexes import init_indexes  # noqa: E402
from app.database.manager import DatabaseManager  # noqa: E402


async def main() -> int:
    setup_logging(settings.log_level, json_logs=False)
    manager = DatabaseManager(settings)
    try:
        await manager.connect()
        report = await init_indexes(manager.database)
    except Exception as exc:
        print(f"Could not initialise the database: {exc}")
        return 1
    finally:
        await manager.disconnect()

    total = sum(len(indexes) for indexes in report.values())
    print(f"Database '{settings.mongodb_db_name}' ready: {len(report)} collections, {total} indexes.")
    for collection, indexes in report.items():
        print(f"  {collection}: {len(indexes)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
