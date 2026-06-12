#!/bin/sh
# Back up the SQLite database using sqlite3's online backup command.
#
# Usage: ./scripts/backup_db.sh [destination_dir]
#
# Defaults to ./data/backups/finance-<timestamp>.db

set -eu

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

DB_PATH="${DATABASE_PATH:-$PROJECT_DIR/data/finance.db}"
DEST_DIR="${1:-$PROJECT_DIR/data/backups}"

mkdir -p "$DEST_DIR"

TIMESTAMP="$(date +%Y%m%d-%H%M%S)"
DEST_FILE="$DEST_DIR/finance-$TIMESTAMP.db"

if [ ! -f "$DB_PATH" ]; then
  echo "Database not found at $DB_PATH" >&2
  exit 1
fi

sqlite3 "$DB_PATH" ".backup '$DEST_FILE'"

echo "Backup written to $DEST_FILE"
