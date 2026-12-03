import re
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

import httpx
from fastapi import APIRouter, HTTPException, Query, Request
from sqlalchemy.dialects.sqlite import insert
from sqlmodel import Session

from .models import ResourceCache

STATS = ("hp", "attack", "defense", "special-attack", "special-defense", "speed")
TYPES = ("normal", "fire", "water", "electric", "grass", "ice", "fighting", "poison",
         "ground", "flying", "psychic", "bug", "rock", "ghost", "dragon", "dark", "steel", "fairy")
router = APIRouter(prefix="/api")


class UpstreamUnavailable(Exception):
    pass


def resource_id(url: str) -> int:
    match = re.search(r"/pokemon(?:-species)?/(\d+)/?$", url)
    if not match:
        raise ValueError("Invalid Pokémon reference")
    return int(match.group(1))


class Catalog:
    """Cache consumed PokéAPI data; each thread uses its own DB session."""

    def __init__(self, engine, client=None):
        self.engine = engine
        self.client = client or httpx.Client(base_url="https://pokeapi.co/api/v2/", timeout=15,
                                            follow_redirects=True)
        self.index_lock = Lock()

    def close(self):
        self.client.close()

    def fetch(self, path):
        try:
            response = self.client.get(path)
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as error:
            raise UpstreamUnavailable("PokéAPI is unavailable. Please retry shortly.") from error

    def cached(self, key, loader):
        with Session(self.engine) as db:
            record = db.get(ResourceCache, key)
            if record:
                return record.payload
        try:
            payload = loader()
        except (KeyError, TypeError, ValueError) as error:
            raise UpstreamUnavailable("PokéAPI returned incomplete data. Please retry.") from error
        with Session(self.engine) as db:
            # Concurrent first reads can fetch the same resource. Preserve one baseline.
            db.exec(insert(ResourceCache).values(key=key, payload=payload)
                    .on_conflict_do_nothing(index_elements=["key"]))
            db.commit()
        return payload

    def index(self):
        def load():
            entries, offset = [], 0
            while True:
                page = self.fetch(f"pokemon?limit=200&offset={offset}")
                rows = page["results"]
                entries.extend({"id": resource_id(row["url"]), "name": row["name"]} for row in rows)
                if not page["next"]:
                    break
                if not rows:
                    raise ValueError("Empty intermediate page")
                offset += len(rows)
            if len({row["id"] for row in entries}) != len(entries):
                raise ValueError("Duplicate catalogue entries")
            return {"items": sorted(entries, key=lambda item: item["id"])}
        with self.index_lock:
            return self.cached("pokemon-index", load)["items"]

    def pokemon(self, pokemon_id):
        def load():
            raw = self.fetch(f"pokemon/{pokemon_id}/")
            stats = {row["stat"]["name"]: row["base_stat"] for row in raw["stats"]}
            types = [row["type"]["name"] for row in sorted(raw["types"], key=lambda row: row["slot"])]
            if raw["id"] != pokemon_id or not 1 <= len(types) <= 2:
                raise ValueError("Invalid Pokémon detail")
            return {"id": raw["id"], "species_id": resource_id(raw["species"]["url"]),
                    "name": raw["name"], "types": types,
                    "stats": {name: int(stats[name]) for name in STATS},
                    "sprite": raw["sprites"]["front_default"]}
        return self.cached(f"pokemon/{pokemon_id}", load)

    def many(self, ids):
        # Request concurrency is bounded and successful results survive later failures.
        with ThreadPoolExecutor(max_workers=6) as pool:
            return list(pool.map(self.pokemon, ids))

    def type_data(self, name):
        def load():
            raw = self.fetch(f"type/{name}/")
            relations = raw["damage_relations"]
            return {"name": name, "relations": {
                key: [item["name"] for item in relations[key]]
                for key in ("double_damage_to", "half_damage_to", "no_damage_to")},
                "pokemon_ids": sorted({resource_id(item["pokemon"]["url"]) for item in raw["pokemon"]})}
        return self.cached(f"type/{name}", load)

    def opponent_data(self, player_ids):
        with ThreadPoolExecutor(max_workers=6) as pool:
            types = list(pool.map(self.type_data, TYPES))
        # Four evenly spaced IDs per type keep first-use latency and upstream traffic bounded.
        # The same pool is used for every difficulty; it is not the complete search space.
        ids = set(player_ids)
        allowed = {entry["id"] for entry in self.index()}
        for kind in types:
            members = [pid for pid in kind["pokemon_ids"] if pid in allowed]
            if members:
                ids.update(members[round(i * (len(members) - 1) / 3)] for i in range(4))
        return self.many(sorted(ids)), {kind["name"]: kind["relations"] for kind in types}


@router.get("/pokemon")
def list_pokemon(request: Request, q: str = Query("", max_length=80),
                 offset: int = Query(0, ge=0), limit: int = Query(24, ge=1, le=48)):
    catalog = request.app.state.catalog
    entries = catalog.index()
    query = q.strip().lower()
    filtered = [entry for entry in entries if query in entry["name"] or query == str(entry["id"])]
    return {"items": catalog.many([entry["id"] for entry in filtered[offset:offset + limit]]),
            "total": len(filtered), "offset": offset, "limit": limit}
