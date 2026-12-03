"""Normalize the current main-series type chart; network access belongs to sync."""
from sqlmodel import select

from .models import ChangeEvent, Pokemon, TypeChart

TYPES = ("normal", "fire", "water", "electric", "grass", "ice", "fighting", "poison",
         "ground", "flying", "psychic", "bug", "rock", "ghost", "dragon", "dark", "steel", "fairy")


def parse_type(raw, expected):
    if raw['name'] != expected:
        raise ValueError('PokéAPI returned a different type')
    damage = dict.fromkeys(TYPES, 1.0)
    seen = set()
    for relation, multiplier in [('no_damage_to', 0.0), ('half_damage_to', 0.5), ('double_damage_to', 2.0)]:
        for row in raw['damage_relations'][relation]:
            name = row['name']
            if name not in damage or name in seen:
                raise ValueError('Invalid or contradictory type relation')
            seen.add(name)
            damage[name] = multiplier
    return TypeChart(name=expected, damage_to=damage)


def save_chart(db, rows, found_at):
    """Called inside sync's write transaction; emit changes for affected stored Pokémon."""
    changes, changed = [], 0
    pokemon = db.exec(select(Pokemon)).all()
    for row in rows:
        old = db.get(TypeChart, row.name)
        if old is not None and old.damage_to != row.damage_to:
            changed += 1
            for defender, value in row.damage_to.items():
                previous = old.damage_to[defender]
                if value == previous:
                    continue
                field = f'type_chart.{row.name}.{defender}'
                for member in pokemon:
                    if {row.name, defender}.intersection(member.types):
                        db.add(ChangeEvent(pokemon_id=member.id, field=field, old_value=previous,
                                           new_value=value, detected_at=found_at))
                        changes.append({'pokemon': member.name, 'field': field, 'old': previous, 'new': value})
        db.merge(row)
    return changed, changes
