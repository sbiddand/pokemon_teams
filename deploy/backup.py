"""Consistent SQLite snapshots; retain the seven latest successful snapshots."""

import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


def backup(source=Path("/data/pokemon.db"), destination=Path("/backups")):
    destination.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    target = destination / f"pokemon-{stamp}.sqlite3"
    temporary = target.with_suffix(".partial")
    try:
        # mode=ro prevents silently backing up a newly created, empty database.
        with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as src:
            with closing(sqlite3.connect(temporary)) as dst:
                os.chmod(temporary, 0o600)
                src.backup(dst)
                if dst.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                    raise RuntimeError("Backup integrity check failed")
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    # Only prune completed snapshots, and only after a verified replacement exists.
    for old in sorted(destination.glob("pokemon-*.sqlite3"))[:-7]:
        old.unlink()
    print(f"Backup: {target.name} ({target.stat().st_size} bytes)")
    return target


if __name__ == "__main__":
    backup()
