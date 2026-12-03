"""Copy the PokéAPI data the app uses into the Pokemon table.

Run before first use and then on a schedule:  python -m app.sync
This is the only code that calls PokéAPI. Request handlers read the database.
"""
import os
import argparse
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import httpx
from sqlmodel import Session, SQLModel
from sqlalchemy import text

from .db import DEFAULT_DATABASE_URL, make_engine
from .models import ChangeEvent, Pokemon
from .type_chart import TYPES, parse_type, save_chart

API_URL = "https://pokeapi.co/api/v2/"
STATS = ("hp", "attack", "defense", "special-attack", "special-defense", "speed")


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


def values(pokemon: Pokemon) -> dict:
    """Only consumed values; dict ordering and upstream metadata do not matter."""
    return {"name": pokemon.name, "types": pokemon.types,
            **{f"stats.{name}": pokemon.stats[name] for name in STATS},
            "species_id": pokemon.species_id, "sprite": pokemon.sprite}


@dataclass
class SyncResult:
    fetched: int
    changed: int
    changes: list[dict]
    failed: list[int | str]
    types_fetched: int = 0
    types_changed: int = 0

    @property
    def events(self):
        return len(self.changes)


def sync(engine, client: httpx.Client, workers: int = 8, *,
         names: list[str] | None = None, now: int | None = None, types_only: bool = False) -> SyncResult:
    """Fetch first, then compare and save against the latest committed baseline.

    If the index cannot be read, nothing is written. A Pokémon whose detail
    fails keeps its previous row, so a bad run never removes good data.
    """
    if types_only and names is not None:
        raise ValueError('Choose either Pokémon names or types-only sync.')
    targets = [] if types_only else (list(dict.fromkeys(name.strip().lower() for name in names))
                                    if names is not None else fetch_index(client))
    if names is not None and any(not re.fullmatch(r"[a-z0-9-]+", name) for name in targets):
        raise ValueError("Use Pokémon names such as pikachu or charizard-mega-x.")

    def load(target):
        try:
            pokemon = parse(get_json(client, f"pokemon/{target}/"))
            if isinstance(target, int) and pokemon.id != target:
                raise ValueError("PokéAPI returned a different Pokémon ID")
            return pokemon
        except (httpx.HTTPError, KeyError, TypeError, ValueError, AttributeError):
            return None

    with ThreadPoolExecutor(workers) as pool:
        results = dict(zip(targets, pool.map(load, targets)))
        def load_type(name):
            try:
                return parse_type(get_json(client, f'type/{name}/'), name)
            except (httpx.HTTPError, KeyError, TypeError, ValueError, AttributeError):
                return None
        type_results = dict(zip(TYPES, pool.map(load_type, TYPES))) if names is None else {}
    type_failed = [f'type/{name}' for name, row in type_results.items() if row is None]
    changes, changed = [], set()
    with Session(engine) as db:
        # Lock before reading the baseline. Fetches never hold the SQLite write lock.
        db.exec(text("BEGIN IMMEDIATE"))
        found_at = int(time.time()) if now is None else now
        # Publish a complete chart together; a partial fetch keeps the last good chart.
        types_changed = 0
        if type_results and not type_failed:
            types_changed, changes = save_chart(db, type_results.values(), found_at)
        for pokemon in filter(None, results.values()):
            previous = db.get(Pokemon, pokemon.id)
            if previous is not None:
                old = values(previous)
                for field, value in values(pokemon).items():
                    if old[field] != value:
                        db.add(ChangeEvent(pokemon_id=pokemon.id, field=field,
                                           old_value=old[field], new_value=value, detected_at=found_at))
                        changes.append({"pokemon": pokemon.name, "field": field,
                                        "old": old[field], "new": value})
                        changed.add(pokemon.id)
            db.merge(pokemon)
        db.commit()
    failed = [target for target, pokemon in results.items() if pokemon is None]
    return SyncResult(len(results) - len(failed), len(changed), changes, failed + type_failed,
                      len(type_results) - len(type_failed), types_changed)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--pokemon", nargs="+", metavar="NAME", help="Sync only these names; skip the index and type chart")
    mode.add_argument("--types-only", action="store_true", help="Refresh just the standard type chart")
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
    except (httpx.HTTPError, KeyError, TypeError, ValueError, AttributeError) as error:
        print(f"Sync failed before saving: {error}", file=sys.stderr)
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
