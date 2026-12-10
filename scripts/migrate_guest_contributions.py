"""Idempotent migration for the guest contribution flow.

What it does:
* adds the new contribution fields with safe defaults;
* adds the new diary guest switches;
* drops the old "one entry per diary and author" unique index;
* creates the current indexes through the normal index specs.

It never deletes contribution documents. Run it once after deploying the
backend, or from the repository root:

    backend/.venv/Scripts/python scripts/migrate_guest_contributions.py --dry-run
    backend/.venv/Scripts/python scripts/migrate_guest_contributions.py
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402
from app.database.indexes import init_indexes  # noqa: E402
from app.database.manager import DatabaseManager  # noqa: E402

OLD_AUTHOR_INDEX = "uniq_contributions_diary_author"


def contribution_defaults(document: dict) -> dict:
    status = document.get("status", "published")
    defaults = {
        "relationship": "other",
        "signature": None,
        "associated_memory_date": None,
        "displayed_anonymously": False,
        "unlock_at": None,
        "is_favourite": False,
        "is_read": False,
        "is_archived": False,
        "is_approved": status == "published",
    }
    return {key: value for key, value in defaults.items() if key not in document}


def diary_defaults(document: dict) -> dict:
    defaults = {
        "allow_anonymous": True,
        "requires_password": False,
        "show_entries_publicly": False,
        "moderation_enabled": False,
    }
    return {key: value for key, value in defaults.items() if key not in document}


async def index_names(collection) -> set[str]:
    return {index["name"] async for index in await collection.list_indexes()}


async def migrate(dry_run: bool) -> int:
    manager = DatabaseManager(settings)
    await manager.connect()
    try:
        db = manager.database
        contributions = db["contributions"]
        diaries = db["diaries"]

        existing_indexes = await index_names(contributions)
        drop_old = OLD_AUTHOR_INDEX in existing_indexes
        print(f"old one-entry index present: {drop_old}")
        if drop_old and not dry_run:
            await contributions.drop_index(OLD_AUTHOR_INDEX)
            print("dropped old one-entry index")

        changed_entries = 0
        async for document in contributions.find({}):
            changes = contribution_defaults(document)
            if not changes:
                continue
            changed_entries += 1
            if not dry_run:
                await contributions.update_one(
                    {"_id": document["_id"]}, {"$set": changes}
                )
        print(f"contributions needing defaults: {changed_entries}")

        changed_diaries = 0
        async for document in diaries.find({}):
            changes = diary_defaults(document)
            if not changes:
                continue
            changed_diaries += 1
            if not dry_run:
                await diaries.update_one(
                    {"_id": document["_id"]}, {"$set": changes}
                )
        print(f"diaries needing guest switches: {changed_diaries}")

        if dry_run:
            print("dry run: no writes, no index changes")
            return 0

        report = await init_indexes(db)
        print(f"indexes ready in {len(report)} collections")
        print("migration complete")
        return 0
    finally:
        await manager.disconnect()


def main() -> int:
    parser = argparse.ArgumentParser(description="Migrate EverPages guest data")
    parser.add_argument("--dry-run", action="store_true", help="Report only, write nothing.")
    args = parser.parse_args()
    return asyncio.run(migrate(args.dry_run))


if __name__ == "__main__":
    raise SystemExit(main())
