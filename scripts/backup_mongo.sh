#!/usr/bin/env bash
# Back up the EverPages database with mongodump (Atlas M0 has no automatic backups).
# Usage: MONGODB_URI="mongodb+srv://..." ./scripts/backup_mongo.sh [output-dir]
set -euo pipefail

if [ -z "${MONGODB_URI:-}" ]; then
  echo "MONGODB_URI is not set." >&2
  exit 1
fi

DB_NAME="${MONGODB_DB_NAME:-everpages}"
OUT_DIR="${1:-backups}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OUT_DIR"
ARCHIVE="$OUT_DIR/${DB_NAME}-${STAMP}.archive.gz"

mongodump --uri "$MONGODB_URI" --db "$DB_NAME" --archive="$ARCHIVE" --gzip
echo "Backup written to $ARCHIVE"
