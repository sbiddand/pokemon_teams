"""Copy the PokéAPI data the app uses into SQLite and record what changed.

  python -m app.sync                     every Pokémon and the type chart
  python -m app.sync --pokemon pikachu   only the named Pokémon
  python -m app.sync --types-only        only the type chart

This is the only code that calls PokéAPI. Request handlers read the database.
"""
import argparse
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import httpx
from sqlalchemy import text
from sqlmodel import Session, SQLModel

from .db import DEFAULT_DATABASE_URL, make_engine
from .models import ChangeEvent, Pokemon
from .type_chart import TYPES, parse_type, save_chart

API_URL = "https://pokeapi.co/api/v2/"
STATS = ("hp", "attack", "defense", "special-attack", "special-defense", "speed")
# A failed or malformed response for one item; that item keeps its stored data.
FETCH_ERRORS = (httpx.HTTPError, KeyError, TypeError, ValueError, AttributeError)


@dataclass
class SyncResult:
    fetched: int = 0
    changed: int = 0
    changes: list[dict] = field(default_factory=list)
    failed: list[int | str] = field(default_factory=list)
    types_fetched: int = 0
    types_changed: int = 0

    @property
    def events(self):
        return len(self.changes)


def get_json(client: httpx.Client, url: str):
    response = client.get(url)
    response.raise_for_status()
    return response.json()


def resource_id(url: str) -> int:
    return int(re.search(r"/(\d+)/?$", url).group(1))


def fetch_index(client: httpx.Client) -> list[int]:
    ids, url = [], "pokemon?limit=200"
    while url:
        page = get_json(client, url)
        ids += [resource_id(row["url"]) for row in page["results"]]
        url = page["next"]
    return ids


def parse(raw: dict) -> Pokemon:
    stats = {row["stat"]["name"]: row["base_stat"] for row in raw["stats"]}
    return Pokemon(
        id=raw["id"],
        name=raw["name"],
        species_id=resource_id(raw["species"]["url"]),
        types=[row["type"]["name"] for row in sorted(raw["types"], key=lambda row: row["slot"])],
        stats={name: stats[name] for name in STATS},
        sprite=raw["sprites"]["front_default"],
    )


def fetch_pokemon(client: httpx.Client, target: int | str) -> Pokemon:
    pokemon = parse(get_json(client, f"pokemon/{target}/"))
    if isinstance(target, int) and pokemon.id != target:
        raise ValueError("PokéAPI returned a different Pokémon ID")
    return pokemon


def fetch_all(fetch, targets, workers: int) -> dict:
    """Fetch targets concurrently, mapping each failure to None."""
    def attempt(target):
        try:
            return fetch(target)
        except FETCH_ERRORS:
            return None

    with ThreadPoolExecutor(workers) as pool:
        return dict(zip(targets, pool.map(attempt, targets)))


def values(pokemon: Pokemon) -> dict:
    """The compared fields, flattened so each stat is its own field."""
    return {"name": pokemon.name, "types": pokemon.types,
            **{f"stats.{name}": pokemon.stats[name] for name in STATS},
            "species_id": pokemon.species_id, "sprite": pokemon.sprite}


def sync(engine, client: httpx.Client, workers: int = 8, *,
         names: list[str] | None = None, now: int | None = None, types_only: bool = False) -> SyncResult:
    """Fetch first, then compare and save inside one write transaction.

    If the index cannot be read, nothing is written. A Pokémon whose fetch fails
    keeps its stored row, and a partial type chart keeps the last complete one.
    New rows set a baseline without events.
    """
    if types_only and names is not None:
        raise ValueError("Choose either Pokémon names or types-only sync.")
    if names is not None:
        targets = list(dict.fromkeys(name.strip().lower() for name in names))
        if any(not re.fullmatch(r"[a-z0-9-]+", name) for name in targets):
            raise ValueError("Use Pokémon names such as pikachu or charizard-mega-x.")
    else:
        targets = [] if types_only else fetch_index(client)

    pokemon = fetch_all(lambda target: fetch_pokemon(client, target), targets, workers)
    types = {} if names is not None else fetch_all(
        lambda name: parse_type(get_json(client, f"type/{name}/"), name), TYPES, workers)
    failed_types = [f"type/{name}" for name, row in types.items() if row is None]
    result = SyncResult(fetched=sum(row is not None for row in pokemon.values()),
                        failed=[target for target, row in pokemon.items() if row is None] + failed_types,
                        types_fetched=len(types) - len(failed_types))

    with Session(engine) as db:
        # Take the write lock before reading the baseline, so overlapping runs
        # compare one after another and record each change once.
        db.exec(text("BEGIN IMMEDIATE"))
        found_at = int(time.time()) if now is None else now
        if types and not failed_types:
            result.types_changed, result.changes = save_chart(db, types.values(), found_at)
        changed = set()
        for new in filter(None, pokemon.values()):
            if (old := db.get(Pokemon, new.id)) is not None:
                before = values(old)
                for key, value in values(new).items():
                    if before[key] != value:
                        db.add(ChangeEvent(pokemon_id=new.id, field=key, old_value=before[key],
                                           new_value=value, detected_at=found_at))
                        result.changes.append({"pokemon": new.name, "field": key,
                                               "old": before[key], "new": value})
                        changed.add(new.id)
            db.merge(new)
        db.commit()
    result.changed = len(changed)
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--pokemon", nargs="+", metavar="NAME", help="sync only these Pokémon; skip the index and type chart")
    mode.add_argument("--types-only", action="store_true", help="refresh only the type chart")
    args = parser.parse_args(argv)
    engine = make_engine(os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL))
    try:
        SQLModel.metadata.create_all(engine)
        with httpx.Client(base_url=API_URL, timeout=15, follow_redirects=True) as client:
            result = sync(engine, client, names=args.pokemon, types_only=args.types_only)
        print(f"Sync finished. Pokémon fetched: {result.fetched}; Pokémon changed: {result.changed}; "
              f"events recorded: {result.events}; failed IDs/names: {result.failed or 'none'}")
        print(f"Type rows fetched: {result.types_fetched}; type rows changed: {result.types_changed}")
        for change in result.changes:
            print(f"{change['pokemon']} {change['field']}: "
                  f"{json.dumps(change['old'])} → {json.dumps(change['new'])}")
        return 1 if result.failed else 0
    except FETCH_ERRORS as error:
        print(f"Sync failed before saving: {error}", file=sys.stderr)
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
