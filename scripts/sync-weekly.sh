#!/bin/sh
# Run from any working directory. Cron must use the API's persistent database.
set -eu
BACKEND_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/../backend" && pwd)
SYNC_PYTHON=${POKEMON_PYTHON:-"$BACKEND_DIR/.venv/bin/python"}
export DATABASE_URL=${DATABASE_URL:-"sqlite:///$BACKEND_DIR/data/pokemon.db"}
cd "$BACKEND_DIR"
printf 'Weekly sync started at %s\n' "$(/bin/date -u '+%Y-%m-%dT%H:%M:%SZ')"
sync_status=0
"$SYNC_PYTHON" -m app.sync || sync_status=$?
printf 'Weekly sync finished at %s; exit=%s\n' "$(/bin/date -u '+%Y-%m-%dT%H:%M:%SZ')" "$sync_status"
exit "$sync_status"
