import httpx

from app.sync import API_URL, STATS

# Synthetic fixture values, not a claim about current PokéAPI data.
ROSTER = {
    1: ("bulbasaur", ["grass", "poison"], 50, 1),
    4: ("charmander", ["fire"], 50, 4),
    6: ("charizard", ["fire", "flying"], 85, 6),
    7: ("squirtle", ["water"], 50, 7),
    9: ("blastoise", ["water"], 85, 9),
    16: ("pidgey", ["normal", "flying"], 40, 16),
    25: ("pikachu", ["electric"], 55, 25),
    74: ("geodude", ["rock", "ground"], 45, 74),
    150: ("mewtwo", ["psychic"], 110, 150),
    10034: ("charizard-mega-x", ["fire", "dragon"], 100, 6),
}
PAGE_SIZE = 4  # Small pages so every sync exercises pagination.


def pokemon_payload(pokemon_id, roster=ROSTER):
    name, types, value, species_id = roster[pokemon_id]
    return {"id": pokemon_id, "name": name,
            "species": {"url": f"{API_URL}pokemon-species/{species_id}/"},
            # Reversed slots check that types are ordered by slot, not list position.
            "types": [{"slot": slot + 1, "type": {"name": kind}} for slot, kind in reversed(list(enumerate(types)))],
            "stats": [{"stat": {"name": name}, "base_stat": value} for name in STATS],
            "sprites": {"front_default": None}}


def mock_client(requests=None, roster=ROSTER, failing=()):
    """A PokéAPI stand-in. IDs in `failing` return 503 for their detail request."""
    requests = [] if requests is None else requests

    def handle(request):
        requests.append(str(request.url))
        last = request.url.path.rstrip("/").split("/")[-1]
        if last == "pokemon":
            offset = int(request.url.params.get("offset", 0))
            ids = list(roster)[offset:offset + PAGE_SIZE]
            more = offset + PAGE_SIZE < len(roster)
            return httpx.Response(200, json={
                "count": len(roster),
                "next": f"{API_URL}pokemon?offset={offset + PAGE_SIZE}&limit={PAGE_SIZE}" if more else None,
                "results": [{"name": roster[pid][0], "url": f"{API_URL}pokemon/{pid}/"} for pid in ids]})
        if last.isdigit() and int(last) in roster and int(last) not in failing:
            return httpx.Response(200, json=pokemon_payload(int(last), roster))
        return httpx.Response(503 if last.isdigit() and int(last) in failing else 404)

    return httpx.Client(base_url=API_URL, transport=httpx.MockTransport(handle))
