import httpx

from app.catalog import STATS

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
}


def pokemon_payload(pokemon_id):
    name, types, value, species_id = ROSTER[pokemon_id]
    return {"id": pokemon_id, "name": name,
            "species": {"url": f"https://pokeapi.co/api/v2/pokemon-species/{species_id}/"},
            "types": [{"slot": slot + 1, "type": {"name": kind}} for slot, kind in enumerate(types)],
            "stats": [{"stat": {"name": name}, "base_stat": value} for name in STATS],
            "sprites": {"front_default": None}}


def mock_client(requests):
    def handle(request):
        requests.append(str(request.url))
        path = request.url.path.rstrip('/').split('/')[-1]
        if '/type/' in request.url.path:
            double, half, zero = RELATIONS.get(path, ([], [], []))
            return httpx.Response(200, json={'damage_relations': {
                'double_damage_to':[{'name':name} for name in double],
                'half_damage_to':[{'name':name} for name in half],
                'no_damage_to':[{'name':name} for name in zero]},
                'pokemon':[{'pokemon':{'url':f'https://pokeapi.co/api/v2/pokemon/{pid}/'}}
                           for pid,value in ROSTER.items() if path in value[1]]})
        if path == "pokemon":
            offset = int(request.url.params.get("offset", 0))
            rows = list(ROSTER.items())[offset:offset + 5]
            return httpx.Response(200, json={"count": len(ROSTER), "next": "next-page" if offset + 5 < len(ROSTER) else None,
                "results": [{"name": value[0], "url": f"https://pokeapi.co/api/v2/pokemon/{pid}/"} for pid, value in rows]})
        if path.isdigit() and int(path) in ROSTER:
            return httpx.Response(200, json=pokemon_payload(int(path)))
        return httpx.Response(404)
    return httpx.Client(base_url="https://pokeapi.co/api/v2/", transport=httpx.MockTransport(handle))
