"""Encrypt existing capsule and letter text with AES-256-GCM.

Old plaintext rows stay readable after the code deploy. Run this once to move
them to encrypted storage:

    backend/.venv/Scripts/python scripts/migrate_encrypt_content.py --dry-run
    backend/.venv/Scripts/python scripts/migrate_encrypt_content.py

The script is idempotent. It never deletes a document and never unsets a
plaintext field unless the new ciphertext decrypts back to the same text.
Keep `CONTENT_ENCRYPTION_KEY` outside the repository and in your password
manager: without it the encrypted text cannot be recovered.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402
from app.core.encryption import (  # noqa: E402
    ContentEncryptionError,
    ensure_content_encryption_ready,
)
from app.core.logging import setup_logging  # noqa: E402
from app.database.manager import DatabaseManager  # noqa: E402
from app.services.content_migration import encrypt_existing_content  # noqa: E402


async def run(dry_run: bool) -> int:
    try:
        cipher = ensure_content_encryption_ready(settings)
    except ContentEncryptionError as exc:
        print(f"Encryption is not configured: {exc}")
        return 1

    manager = DatabaseManager(settings)
    await manager.connect()
    try:
        report = await encrypt_existing_content(
            manager.database, cipher, dry_run=dry_run
        )
    finally:
        await manager.disconnect()

    print(f"key id: {cipher.key_id}")
    print(f"capsules encrypted: {report.capsules_encrypted}")
    print(f"letters encrypted: {report.letters_encrypted}")
    print(f"already encrypted: {report.already_encrypted}")
    print(f"failed: {len(report.failed)}")
    for item in report.failed:
        print(f"  {item}")
    if dry_run:
        print("dry run: no writes")
    else:
        print("migration complete")
    return 1 if report.failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Encrypt EverPages content at rest")
    parser.add_argument("--dry-run", action="store_true", help="Report only, write nothing.")
    args = parser.parse_args()
    setup_logging(settings.log_level, json_logs=False)
    return asyncio.run(run(args.dry_run))


if __name__ == "__main__":
    raise SystemExit(main())
