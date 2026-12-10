"""Run scheduled EverPages work: due letters and capsule unlocks.

Examples:
    python ../scripts/run_scheduler.py --once      # one pass, for a cron job
    python ../scripts/run_scheduler.py             # loop every SCHEDULER_INTERVAL_SECONDS

Render Cron Job command:
    python scripts/run_scheduler.py --once
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402
from app.core.logging import setup_logging  # noqa: E402
from app.database.manager import DatabaseManager  # noqa: E402
from app.scheduler import build_delivery_service  # noqa: E402


async def run_once() -> int:
    manager = DatabaseManager(settings)
    try:
        await manager.connect()
        service = build_delivery_service(manager, settings)
        report = await service.run_once()
    except Exception as exc:
        print(f"Scheduler pass failed: {exc}")
        return 1
    finally:
        await manager.disconnect()

    print(f"Scheduler pass complete: {report.as_dict()}")
    if not settings.email_configured and report.letters_skipped:
        print("Email is not configured, so due letters stay scheduled.")
    return 0


async def run_forever() -> int:
    manager = DatabaseManager(settings)
    await manager.connect()
    service = build_delivery_service(manager, settings)
    print(
        f"Scheduler running every {settings.scheduler_interval_seconds}s. "
        "Press Ctrl+C to stop."
    )
    try:
        while True:
            report = await service.run_once()
            print(f"pass complete: {report.as_dict()}", flush=True)
            await asyncio.sleep(settings.scheduler_interval_seconds)
    except (KeyboardInterrupt, asyncio.CancelledError):
        return 0
    finally:
        await manager.disconnect()


def main() -> int:
    parser = argparse.ArgumentParser(description="EverPages scheduled work")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run one pass and exit (recommended for Render Cron Jobs).",
    )
    args = parser.parse_args()

    setup_logging(settings.log_level, json_logs=False)
    if args.once:
        return asyncio.run(run_once())
    return asyncio.run(run_forever())


if __name__ == "__main__":
    raise SystemExit(main())
