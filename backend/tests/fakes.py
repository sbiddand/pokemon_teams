import httpx

from app.sync import API_URL, STATS
from app.type_chart import TYPES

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


RELATIONS = {
    'fire': (['grass','ice','bug','steel'], ['fire','water','rock','dragon'], []),
    'water': (['fire','ground','rock'], ['water','grass','dragon'], []),
    'grass': (['water','ground','rock'], ['fire','grass','poison','flying','bug','dragon','steel'], []),
    'electric': (['water','flying'], ['electric','grass','dragon'], ['ground']),
    'normal': ([], ['rock','steel'], ['ghost']),
    'ground': (['fire','electric','poison','rock','steel'], ['grass','bug'], ['flying']),
    'flying': (['grass','fighting','bug'], ['electric','rock','steel'], []),
    'rock': (['fire','ice','flying','bug'], ['fighting','ground','steel'], []),
    'poison': (['grass','fairy'], ['poison','ground','rock','ghost'], ['steel']),
    'psychic': (['fighting','poison'], ['psychic','steel'], ['dark']),
    'ice': (['grass','ground','flying','dragon'], ['fire','water','ice','steel'], []),
    'fighting': (['normal','ice','rock','dark','steel'], ['poison','flying','psychic','bug','fairy'], ['ghost']),
    'bug': (['grass','psychic','dark'], ['fire','fighting','poison','flying','ghost','steel','fairy'], []),
    'ghost': (['psychic','ghost'], ['dark'], ['normal']),
    'dragon': (['dragon'], ['steel'], ['fairy']),
    'dark': (['psychic','ghost'], ['fighting','dark','fairy'], []),
    'steel': (['ice','rock','fairy'], ['fire','water','electric','steel'], []),
    'fairy': (['fighting','dragon','dark'], ['fire','poison','steel'], []),
}


def pokemon_payload(pokemon_id, roster=ROSTER, overrides=None):
    name, types, value, species_id = roster[pokemon_id]
    changes = overrides or {}
    name, types, species_id = changes.get("name", name), changes.get("types", types), changes.get("species_id", species_id)
    return {"id": pokemon_id, "name": name,
            "species": {"url": f"{API_URL}pokemon-species/{species_id}/"},
            # Reversed slots check that types are ordered by slot, not list position.
            "types": [{"slot": slot + 1, "type": {"name": kind}} for slot, kind in reversed(list(enumerate(types)))],
            "stats": [{"stat": {"name": name}, "base_stat": changes.get(f"stats.{name}", value)} for name in STATS],
            "sprites": {"front_default": changes.get("sprite")}}


def mock_client(requests=None, roster=ROSTER, failing=(), overrides=None, type_overrides=None, failing_types=()):
    """A PokéAPI stand-in. IDs in `failing` return 503 for their detail request."""
    requests = [] if requests is None else requests

    def handle(request):
        requests.append(str(request.url))
        last = request.url.path.rstrip("/").split("/")[-1]
        if request.url.path.rstrip('/').split('/')[-2] == 'type':
            if last in failing_types:
                return httpx.Response(503)
            if last not in TYPES:
                return httpx.Response(404)
            damage = dict.fromkeys(TYPES, 1.0)
            for names, value in zip(RELATIONS[last], [2.0, 0.5, 0.0]):
                damage.update(dict.fromkeys(names, value))
            damage.update((type_overrides or {}).get(last, {}))
            return httpx.Response(200, json={'name': last, 'damage_relations': {
                key: [{'name': kind} for kind, value in damage.items() if value == multiplier]
                for key, multiplier in [('double_damage_to', 2.0), ('half_damage_to', 0.5), ('no_damage_to', 0.0)]}})
        if last == "pokemon":
            offset = int(request.url.params.get("offset", 0))
            ids = list(roster)[offset:offset + PAGE_SIZE]
            more = offset + PAGE_SIZE < len(roster)
            return httpx.Response(200, json={
                "count": len(roster),
                "next": f"{API_URL}pokemon?offset={offset + PAGE_SIZE}&limit={PAGE_SIZE}" if more else None,
                "results": [{"name": roster[pid][0], "url": f"{API_URL}pokemon/{pid}/"} for pid in ids]})
        pokemon_id = int(last) if last.isdigit() else next((pid for pid, row in roster.items() if row[0] == last), None)
        if pokemon_id in roster and pokemon_id not in failing:
            return httpx.Response(200, json=pokemon_payload(pokemon_id, roster, (overrides or {}).get(pokemon_id)))
        return httpx.Response(503 if pokemon_id in failing else 404)

    return httpx.Client(base_url=API_URL, transport=httpx.MockTransport(handle))
