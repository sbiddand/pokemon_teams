"""Make selected stored stats stale, then let the normal sync find the changes.

Example: python -m app.demo rewind pikachu:speed=80 squirtle:attack=40
This CLI never calls PokéAPI and never inserts change events.
"""
import argparse
import os
import re
import sys

from sqlalchemy import text
from sqlmodel import Session, select

from .db import DEFAULT_DATABASE_URL, make_engine
from .models import Pokemon
from .sync import STATS


def rewind(engine, edits: list[str]) -> list[dict]:
    changes, seen, pending = [], set(), {}
    with Session(engine) as db:
        db.exec(text("BEGIN IMMEDIATE"))
        # Validate every edit before saving any of them.
        for edit in edits:
            match = re.fullmatch(r"([a-z0-9-]+):([a-z-]+)=(\d+)", edit.strip().lower())
            if not match:
                raise ValueError(f"Invalid edit {edit!r}; use pokemon:stat=integer.")
            name, stat, value = match.groups()
            if stat not in STATS:
                raise ValueError(f"Unknown stat {stat!r}; choose one of {', '.join(STATS)}.")
            pokemon = db.exec(select(Pokemon).where(Pokemon.name == name)).first()
            if pokemon is None:
                raise ValueError(f"{name} is not stored. Run python -m app.sync --pokemon {name} first.")
            key = (pokemon.id, stat)
            if key in seen:
                raise ValueError(f"Duplicate edit for {name}:{stat}.")
            seen.add(key)
            value = int(value)
            old = pokemon.stats[stat]
            if old == value:
                raise ValueError(f"No change: {name}:{stat} is already {value}.")
            row, stats = pending.setdefault(pokemon.id, (pokemon, dict(pokemon.stats)))
            stats[stat] = value
            changes.append({"pokemon": name, "stat": stat, "old": old, "new": value})
        for pokemon, stats in pending.values():
            pokemon.stats = stats  # Replace the JSON value so SQLAlchemy tracks the update.
            db.add(pokemon)
        db.commit()
    return changes


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("rewind", help="Edit only the stored copy; record no event")
    command.add_argument("edits", nargs="+", metavar="POKEMON:STAT=VALUE")
    args = parser.parse_args(argv)
    engine = make_engine(os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL))
    try:
        changes = rewind(engine, args.edits)
        for change in changes:
            print(f"Stored {change['pokemon']} {change['stat']}: {change['old']} → {change['new']}")
        print(f"Rewound {len(changes)} stat(s). No events recorded. Run app.sync to fetch real values.")
        return 0
    except ValueError as error:
        print(f"Rewind rejected; nothing saved: {error}", file=sys.stderr)
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
