#!/bin/sh
# Called by the host's cron; API, sync and backup share Compose's named volumes.
set -eu
cd "$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
case "${1:-}" in
    sync) set -- python -m app.sync ;;
    backup) set -- python /app/deploy/backup.py ;;
    *) echo 'Usage: deploy/job.sh sync|backup' >&2; exit 2 ;;
esac
exec /usr/bin/flock -n /tmp/pokemon-teams-maintenance.lock \
    /usr/bin/docker compose run --rm --no-deps app "$@"
