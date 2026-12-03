"""Copy the PokéAPI data the app uses into the Pokemon table.

Run before first use and then on a schedule:  python -m app.sync
This is the only code that calls PokéAPI. Request handlers read the database.
"""
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import httpx
from sqlmodel import Session, SQLModel

from .db import DEFAULT_DATABASE_URL, make_engine
from .models import Pokemon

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


def sync(engine, client: httpx.Client, workers: int = 8) -> list[int]:
    """Upsert every Pokémon and return the IDs that failed.

    If the index cannot be read, nothing is written. A Pokémon whose detail
    fails keeps its previous row, so a bad run never removes good data.
    """
    ids = fetch_index(client)

    def load(pokemon_id):
        try:
            return parse(get_json(client, f"pokemon/{pokemon_id}/"))
        except (httpx.HTTPError, KeyError, TypeError, ValueError, AttributeError):
            return None

    with ThreadPoolExecutor(workers) as pool:
        results = dict(zip(ids, pool.map(load, ids)))
    with Session(engine) as db:
        for pokemon in filter(None, results.values()):
            db.merge(pokemon)
        db.commit()
    return [pokemon_id for pokemon_id, pokemon in results.items() if pokemon is None]


def main() -> int:
    engine = make_engine(os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL))
    SQLModel.metadata.create_all(engine)
    with httpx.Client(base_url=API_URL, timeout=15, follow_redirects=True) as client:
        failed = sync(engine, client)
    print(f"Sync finished. Failed: {failed or 'none'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
