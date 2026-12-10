"""Encrypt old plaintext and move old-key ciphertext to the active key.

Run this after the first encryption deploy, and again during a key rotation:

    backend/.venv/Scripts/python scripts/migrate_encrypt_content.py --dry-run
    backend/.venv/Scripts/python scripts/migrate_encrypt_content.py

The script is idempotent. It never deletes a document and never unsets a
plaintext field unless the new ciphertext decrypts back to the same text.
It re-encrypts values written with an old key after the new active key is
set. Keep old keys in CONTENT_ENCRYPTION_OLD_KEYS until this reports zero
re-encrypted rows and zero failures.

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
from app.services.content_migration import (  # noqa: E402
    ContentMigrationReport,
    encrypt_existing_content,
    reencrypt_existing_content,
)


async def run(dry_run: bool) -> int:
    try:
        cipher = ensure_content_encryption_ready(settings)
    except ContentEncryptionError as exc:
        print(f"Encryption is not configured: {exc}")
        return 1

    manager = DatabaseManager(settings)
    report = ContentMigrationReport()
    await manager.connect()
    try:
        await reencrypt_existing_content(
            manager.database, cipher, dry_run=dry_run, report=report
        )
        await encrypt_existing_content(
            manager.database, cipher, dry_run=dry_run, report=report
        )
    finally:
        await manager.disconnect()

    print(f"active key id: {cipher.key_id}")
    print(f"old key ids available: {', '.join(cipher.old_key_ids) or 'none'}")
    print(f"capsules encrypted from plaintext: {report.capsules_encrypted}")
    print(f"letters encrypted from plaintext: {report.letters_encrypted}")
    print(f"capsules re-encrypted from old keys: {report.capsules_reencrypted}")
    print(f"letters re-encrypted from old keys: {report.letters_reencrypted}")
    print(f"already encrypted with active key: {report.already_encrypted}")
    print(f"failed: {len(report.failed)}")
    for item in report.failed:
        print(f"  {item}")
    if dry_run:
        print("dry run: no writes")
    else:
        print("migration complete")
    if report.capsules_reencrypted or report.letters_reencrypted:
        print("Run again after the rotation to confirm zero re-encrypted rows.")
    return 1 if report.failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Encrypt EverPages content at rest")
    parser.add_argument("--dry-run", action="store_true", help="Report only, write nothing.")
    args = parser.parse_args()
    setup_logging(settings.log_level, json_logs=False)
    return asyncio.run(run(args.dry_run))


if __name__ == "__main__":
    raise SystemExit(main())
