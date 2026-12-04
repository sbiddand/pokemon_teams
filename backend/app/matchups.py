"""Deterministic difficulty under an explicit proxy model, not battle simulation."""
import math
from enum import Enum
from statistics import mean

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlmodel import select

from .db import Database
from .identity import CurrentProfile
from .models import Pokemon, TypeChart
from .teams import owned_team, team_views
from .type_chart import TYPES

router = APIRouter(prefix="/api/teams")
MODEL_VERSION = "type-stats-v2"
# Share of each component in a pair score. Also returned to the UI as `method`.
WEIGHTS = {"type pressure": 0.6, "base-stat total": 0.3, "speed": 0.1}


class Difficulty(str, Enum):
    easy = "easy"
    medium = "medium"
    hard = "hard"


class OpponentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    difficulty: Difficulty


def effectiveness(attack_type, defender_types, chart):
    multiplier = 1.0
    for defender in defender_types:
        multiplier *= chart[attack_type][defender]
    return multiplier


def best_attack(attacker, defender, chart):
    return max(effectiveness(kind, defender["types"], chart) for kind in attacker["types"])


def type_signal(multiplier):
    return -3.0 if multiplier == 0 else math.log2(multiplier)


def weighted_term(name, opponent, player, divisor):
    weight = WEIGHTS[name]
    return {"weight": weight, "opponent": opponent, "player": player,
            "divisor": divisor, "value": weight * (opponent - player) / divisor}


def pair_calculation(candidate, player, chart):
    """The existing formula, with its inputs retained for the explanation."""
    offense = type_signal(best_attack(candidate, player, chart))
    defense = type_signal(best_attack(player, candidate, chart))
    candidate_total, player_total = sum(candidate["stats"].values()), sum(player["stats"].values())
    candidate_speed, player_speed = candidate["stats"]["speed"], player["stats"]["speed"]
    parts = {
        "type": weighted_term("type pressure", offense, defense, 5),
        "stats": weighted_term("base-stat total", candidate_total, player_total, max(candidate_total, player_total, 1)),
        "speed": weighted_term("speed", candidate_speed, player_speed, max(candidate_speed, player_speed, 1)),
    }
    parts["total"] = parts["type"]["value"] + parts["stats"]["value"] + parts["speed"]["value"]
    return parts


def pair_score(candidate, player, chart):
    """Positive favors candidate. Antisymmetric, with bounded comparable components."""
    return pair_calculation(candidate, player, chart)["total"]


def generate(player, candidates, chart, difficulty):
    if not player:
        raise ValueError("Add at least one Pokémon before generating an opponent.")
    ranked = [(pokemon, mean(pair_score(pokemon, target, chart) for target in player))
              for pokemon in candidates]
    if difficulty == Difficulty.easy:
        ranked.sort(key=lambda row: (row[1], row[0]["id"]))
    elif difficulty == Difficulty.hard:
        ranked.sort(key=lambda row: (-row[1], row[0]["id"]))
    else:
        ranked.sort(key=lambda row: (abs(row[1]), row[0]["id"]))
    chosen, species = [], set()
    for pokemon, score in ranked:
        if pokemon["species_id"] not in species:
            chosen.append((pokemon, score))
            species.add(pokemon["species_id"])
        if len(chosen) == len(player):
            break
    if len(chosen) != len(player):
        raise ValueError("Not enough distinct species available to make an equal-sized opponent.")
    explanations = []
    for pokemon, score in chosen:
        matchups = sorted(player, key=lambda target: (pair_score(pokemon, target, chart), target["id"]))
        weakest, strongest = matchups[0], matchups[-1]
        explanations.append({"pokemon_id": pokemon["id"], "score": round(score, 4),
            "best_against": strongest["name"], "watch_out_for": weakest["name"],
            "attack_multiplier": best_attack(pokemon, strongest, chart),
            "incoming_multiplier": best_attack(weakest, pokemon, chart),
            # Expose every pair in saved-team order; selection above is unchanged.
            "matchups": [{"pokemon_id": target["id"], "name": target["name"],
                "score": round(pair_score(pokemon, target, chart), 4),
                "attack_multiplier": best_attack(pokemon, target, chart),
                "incoming_multiplier": best_attack(target, pokemon, chart),
                "calculation": pair_calculation(pokemon, target, chart)}
                for target in player]})
    score = mean(score for _, score in chosen)
    return {"difficulty": difficulty, "pokemon": [pokemon for pokemon, _ in chosen],
            "score": round(score, 4), "explanations": explanations,
            "score_calculation": {
                "pair_count": len(chosen) * len(player),
                "total_pair_score": math.fsum(m["calculation"]["total"] for e in explanations for m in e["matchups"]),
            },
            "model_version": MODEL_VERSION, "candidate_count": len(candidates),
            "method": ", ".join(f"{weight:.0%} {name}" for name, weight in WEIGHTS.items()),
            "assessment": "Balanced by this model" if abs(score) <= 0.08 else
                ("Opponent favored by this model" if score > 0 else "Your team favored by this model"),
            "limitation": "Chosen from the locally synced catalogue. Scores are not win probabilities; moves, abilities, items and battle turns are not modeled."}


@router.post("/{team_id}/opponents")
def generate_opponent(team_id: str, data: OpponentInput, profile: CurrentProfile, db: Database):
    team = owned_team(team_id, profile, db)
    player = [pokemon.model_dump() for pokemon in team_views([team], db)[0]["pokemon"]]
    if not player:
        raise HTTPException(422, "Add at least one Pokémon before generating an opponent.")
    chart = {row.name: row.damage_to for row in db.exec(select(TypeChart)).all()}
    if set(chart) != set(TYPES) or any(set(row) != set(TYPES) for row in chart.values()):
        raise HTTPException(503, "Matchup data is not ready yet. Please try again after the next catalogue sync.")
    if any(not set(pokemon["types"]).issubset(chart) for pokemon in player):
        raise HTTPException(422, "This team has a type outside the supported standard type chart.")
    candidates = [row.model_dump() for row in db.exec(select(Pokemon).order_by(Pokemon.id)).all()
                  if row.types and set(row.types).issubset(chart)]
    try:
        return generate(player, candidates, chart, data.difficulty)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
