"""Normalize and save the main-series type chart. Network access belongs to sync."""
from sqlmodel import select

from .models import ChangeEvent, Pokemon, TypeChart

TYPES = ("normal", "fire", "water", "electric", "grass", "ice", "fighting", "poison",
         "ground", "flying", "psychic", "bug", "rock", "ghost", "dragon", "dark", "steel", "fairy")
RELATIONS = (("no_damage_to", 0.0), ("half_damage_to", 0.5), ("double_damage_to", 2.0))


def parse_type(raw, expected):
    """Turn one PokéAPI type into outgoing multipliers; unlisted defenders are 1×."""
    if raw["name"] != expected:
        raise ValueError("PokéAPI returned a different type")
    damage, seen = dict.fromkeys(TYPES, 1.0), set()
    for relation, multiplier in RELATIONS:
        for row in raw["damage_relations"][relation]:
            if row["name"] not in damage or row["name"] in seen:
                raise ValueError("Invalid or contradictory type relation")
            seen.add(row["name"])
            damage[row["name"]] = multiplier
    return TypeChart(name=expected, damage_to=damage)


def save_chart(db, rows, found_at):
    """Save the chart inside sync's transaction and return (rows changed, changes).

    A changed multiplier becomes an event for every stored Pokémon with either
    the attacking or the defending type, since both sides of the matchup move.
    """
    changed, changes, stored = 0, [], None
    for row in rows:
        old = db.get(TypeChart, row.name)
        if old is not None and old.damage_to != row.damage_to:
            changed += 1
            if stored is None:
                stored = db.exec(select(Pokemon)).all()
            for defender, value in row.damage_to.items():
                previous = old.damage_to[defender]
                if value == previous:
                    continue
                field = f"type_chart.{row.name}.{defender}"
                for pokemon in stored:
                    if {row.name, defender} & set(pokemon.types):
                        db.add(ChangeEvent(pokemon_id=pokemon.id, field=field, old_value=previous,
                                           new_value=value, detected_at=found_at))
                        changes.append({"pokemon": pokemon.name, "field": field, "old": previous, "new": value})
        db.merge(row)
    return changed, changes
