"""Deterministic difficulty under an explicit proxy model, not battle simulation."""
import math
from enum import Enum
from statistics import mean

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict

from .identity import CurrentProfile, Database
from .teams import owned_team, team_view

router = APIRouter(prefix="/api/teams")
MODEL_VERSION = "type-stats-v1"


class Difficulty(str, Enum):
    easy = "easy"
    medium = "medium"
    hard = "hard"


class OpponentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    difficulty: Difficulty


def effectiveness(attack_type, defender_types, chart):
    multiplier = 1.0
    relations = chart[attack_type]
    for defender in defender_types:
        if defender in relations["no_damage_to"]:
            return 0.0
        if defender in relations["double_damage_to"]:
            multiplier *= 2
        elif defender in relations["half_damage_to"]:
            multiplier *= 0.5
    return multiplier


def best_attack(attacker, defender, chart):
    return max(effectiveness(kind, defender["types"], chart) for kind in attacker["types"])


def type_signal(multiplier):
    return -3.0 if multiplier == 0 else math.log2(multiplier)


def pair_score(candidate, player, chart):
    """Positive favors candidate. Antisymmetric, with bounded comparable components."""
    offense = type_signal(best_attack(candidate, player, chart))
    defense = type_signal(best_attack(player, candidate, chart))
    candidate_total, player_total = sum(candidate["stats"].values()), sum(player["stats"].values())
    candidate_speed, player_speed = candidate["stats"]["speed"], player["stats"]["speed"]
    return (0.6 * (offense - defense) / 5
            + 0.3 * (candidate_total - player_total) / max(candidate_total, player_total)
            + 0.1 * (candidate_speed - player_speed) / max(candidate_speed, player_speed))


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
            "incoming_multiplier": best_attack(weakest, pokemon, chart)})
    score = mean(score for _, score in chosen)
    return {"difficulty": difficulty, "pokemon": [pokemon for pokemon, _ in chosen],
            "score": round(score, 4), "explanations": explanations,
            "model_version": MODEL_VERSION, "candidate_count": len(candidates),
            "assessment": "Balanced by this model" if abs(score) <= 0.08 else
                ("Opponent favored by this model" if score > 0 else "Your team favored by this model"),
            "limitation": "Closest available matchup in a bounded candidate pool. Scores are not win probabilities; moves, abilities, items and battle turns are not modeled."}


@router.post("/{team_id}/opponents")
def generate_opponent(team_id: str, data: OpponentInput, request: Request, profile: CurrentProfile, db: Database):
    team = owned_team(team_id, profile.id, db)
    catalog = request.app.state.catalog
    player = team_view(team, db, catalog)["pokemon"]
    if not player:
        raise HTTPException(422, "Add at least one Pokémon before generating an opponent.")
    candidates, chart = catalog.opponent_data([pokemon["id"] for pokemon in player])
    try:
        return generate(player, candidates, chart, data.difficulty)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
