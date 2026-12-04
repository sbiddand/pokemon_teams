import pytest
from sqlalchemy import delete
from sqlmodel import Session, select

from app.matchups import Difficulty, effectiveness, generate, pair_calculation, pair_score
from app.models import Pokemon, TypeChart


@pytest.fixture
def chart(client):
    with Session(client.app.state.engine) as db:
        return {row.name: row.damage_to for row in db.exec(select(TypeChart)).all()}


def test_type_direction_dual_types_and_immunity(chart):
    assert effectiveness("water", ["fire"], chart) == 2
    assert effectiveness("fire", ["water"], chart) == 0.5
    assert effectiveness("water", ["rock", "ground"], chart) == 4
    assert effectiveness("grass", ["fire", "flying"], chart) == 0.25
    assert effectiveness("electric", ["water", "ground"], chart) == 0
    assert effectiveness("normal", ["ghost"], chart) == 0


def test_pair_score_is_antisymmetric_and_self_neutral(client, chart):
    with Session(client.app.state.engine) as db:
        a, b = [db.get(Pokemon, pid).model_dump() for pid in [4, 7]]
    assert pair_score(a, b, chart) == pytest.approx(-pair_score(b, a, chart))
    assert pair_score(a, a, chart) == 0
    assert pair_score(b, a, chart) > 0


@pytest.mark.parametrize("size", range(1, 7))
def test_difficulties_equal_size_unique_species_ordered_and_repeatable(trainer, size):
    ids = [1, 4, 7, 16, 25, 150][:size]
    team = trainer.post("/api/teams", json={"name": "Calibration", "pokemon_ids": ids}).json()
    url = f"/api/teams/{team['id']}/opponents"
    outputs = []
    for difficulty in ["easy", "medium", "hard"]:
        response = trainer.post(url, json={"difficulty": difficulty})
        assert response.status_code == 200
        result = response.json()
        assert len(result["pokemon"]) == size
        assert len({p["species_id"] for p in result["pokemon"]}) == size
        assert len(result["explanations"]) == size
        for explanation in result["explanations"]:
            assert [m["pokemon_id"] for m in explanation["matchups"]] == ids
            assert [m["name"] for m in explanation["matchups"]] == [p["name"] for p in team["pokemon"]]
        assert result["model_version"] == "type-stats-v2"
        assert result["method"] == "60% type pressure, 30% base-stat total, 10% speed"
        assert result["score_calculation"]["pair_count"] == size * size
        assert result["score_calculation"]["total_pair_score"] / (size * size) == pytest.approx(result["score"], abs=0.00005)
        outputs.append(result)
    assert outputs[0]["score"] <= outputs[1]["score"] <= outputs[2]["score"]
    assert trainer.post(url, json={"difficulty": "hard"}).json() == outputs[2]
    saved = trainer.post(
        "/api/teams", json={"name": "Rival", "pokemon_ids": [p["id"] for p in outputs[2]["pokemon"]]}
    )
    assert saved.status_code == 201


def test_full_explanations_show_both_directions_and_even_pairs(client, chart):
    with Session(client.app.state.engine) as db:
        player = [db.get(Pokemon, pid).model_dump() for pid in [4, 1, 7]]
    result = generate(player, player, chart, Difficulty.hard)
    squirtle = next(reason for reason in result["explanations"] if reason["pokemon_id"] == 7)
    assert [{k: v for k, v in matchup.items() if k != "calculation"} for matchup in squirtle["matchups"]] == [
        {"pokemon_id": 4, "name": "charmander", "score": 0.24,
         "attack_multiplier": 2.0, "incoming_multiplier": 0.5},
        {"pokemon_id": 1, "name": "bulbasaur", "score": -0.24,
         "attack_multiplier": 0.5, "incoming_multiplier": 2.0},
        {"pokemon_id": 7, "name": "squirtle", "score": 0.0,
         "attack_multiplier": 0.5, "incoming_multiplier": 0.5},
    ]


def test_calculation_exposes_real_inputs_and_weighted_contributions(client, chart):
    with Session(client.app.state.engine) as db:
        candidate, player = [db.get(Pokemon, pid).model_dump() for pid in [7, 6]]
    calculation = pair_calculation(candidate, player, chart)
    assert calculation["type"] == {"weight": 0.6, "opponent": 1, "player": 0, "divisor": 5, "value": 0.12}
    assert calculation["stats"] == {"weight": 0.3, "opponent": 300, "player": 510, "divisor": 510, "value": pytest.approx(-0.12352941176470588)}
    assert calculation["speed"] == {"weight": 0.1, "opponent": 50, "player": 85, "divisor": 85, "value": pytest.approx(-0.041176470588235294)}
    assert calculation["total"] == pytest.approx(-0.04470588235294118)
    assert pair_score(candidate, player, chart) == calculation["total"]


def test_calculation_explains_immunity_and_zero_stat_denominators(client, chart):
    with Session(client.app.state.engine) as db:
        candidate, player = [db.get(Pokemon, pid).model_dump() for pid in [25, 74]]
    calculation = pair_calculation(candidate, player, chart)
    assert calculation["type"] == {"weight": 0.6, "opponent": -3, "player": 1, "divisor": 5, "value": -0.48}
    zero = {"types": ["fire"], "stats": {"hp": 0, "speed": 0}}
    calculation = pair_calculation(zero, zero, chart)
    assert calculation["stats"]["divisor"] == calculation["speed"]["divisor"] == 1
    assert calculation["total"] == 0


def test_full_explanations_preserve_immunity_and_dual_type_multipliers(client, chart):
    with Session(client.app.state.engine) as db:
        player = [db.get(Pokemon, pid).model_dump() for pid in [74, 25, 7]]
    result = generate(player, player, chart, Difficulty.hard)
    reasons = {reason["pokemon_id"]: reason["matchups"] for reason in result["explanations"]}
    assert reasons[25][0]["attack_multiplier"] == 0  # Electric cannot hit Ground.
    assert reasons[25][0]["incoming_multiplier"] == 2
    assert reasons[7][0]["attack_multiplier"] == 4  # Water hits both Rock and Ground.
    assert reasons[7][0]["incoming_multiplier"] == 1


def test_empty_team_and_invalid_difficulty(trainer):
    team = trainer.post("/api/teams", json={"name": "Draft", "pokemon_ids": []}).json()
    url = f"/api/teams/{team['id']}/opponents"
    assert trainer.post(url, json={"difficulty": "medium"}).status_code == 422
    assert trainer.post(url, json={"difficulty": "impossible"}).status_code == 422


def test_opponent_requires_team_ownership(trainer):
    team = trainer.post("/api/teams", json={"name": "Private", "pokemon_ids": [7]}).json()
    url = f"/api/teams/{team['id']}/opponents"
    trainer.post("/api/session", json={"username": "misty"})
    assert trainer.post(url, json={"difficulty": "hard"}).status_code == 404
    trainer.delete("/api/session")
    assert trainer.post(url, json={"difficulty": "hard"}).status_code == 401


def test_generator_uses_all_local_candidates_and_never_fetches(trainer, monkeypatch):
    import app.sync as module

    def no_network(*args, **kwargs):
        raise AssertionError("Request-time PokéAPI access")

    monkeypatch.setattr(module, "get_json", no_network)
    team = trainer.post("/api/teams", json={"name": "Local", "pokemon_ids": [7]}).json()
    response = trainer.post(f"/api/teams/{team['id']}/opponents", json={"difficulty": "hard"})
    assert response.status_code == 200
    assert response.json()["candidate_count"] == 10


def test_missing_type_data_is_actionable_and_zero_stats_are_finite(trainer, chart):
    from app.matchups import pair_score

    zero = {"types": ["fire"], "stats": {"hp": 0, "speed": 0}}
    assert pair_score(zero, zero, chart) == 0
    team = trainer.post("/api/teams", json={"name": "Needs data", "pokemon_ids": [7]}).json()
    with Session(trainer.app.state.engine) as db:
        db.exec(delete(TypeChart))
        db.commit()
    response = trainer.post(f"/api/teams/{team['id']}/opponents", json={"difficulty": "hard"})
    assert response.status_code == 503
    assert "catalogue sync" in response.json()["detail"]
