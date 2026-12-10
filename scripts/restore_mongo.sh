#!/usr/bin/env bash
# Restore an EverPages mongodump archive.
# Usage: MONGODB_URI="..." ./scripts/restore_mongo.sh backups/everpages-....archive.gz
set -euo pipefail

if [ -z "${MONGODB_URI:-}" ]; then
  echo "MONGODB_URI is not set." >&2
  exit 1
fi
if [ -z "${1:-}" ]; then
  echo "Pass the archive path." >&2
  exit 1
fi

DB_NAME="${MONGODB_DB_NAME:-everpages}"
ARCHIVE="$1"

echo "This restores into database '$DB_NAME' and can overwrite documents."
read -r -p "Type the database name to continue: " CONFIRM
if [ "$CONFIRM" != "$DB_NAME" ]; then
  echo "Restore cancelled."
  exit 1
fi

mongorestore --uri "$MONGODB_URI" --nsInclude="${DB_NAME}.*" --archive="$ARCHIVE" --gzip
echo "Restore finished from $ARCHIVE"
