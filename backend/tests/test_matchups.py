import pytest
from sqlalchemy import delete
from sqlmodel import Session, select

from app.matchups import effectiveness, pair_score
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
        assert result["model_version"] == "type-stats-v2"
        assert result["method"] == "60% type pressure, 30% base-stat total, 10% speed"
        outputs.append(result)
    assert outputs[0]["score"] <= outputs[1]["score"] <= outputs[2]["score"]
    assert trainer.post(url, json={"difficulty": "hard"}).json() == outputs[2]
    saved = trainer.post(
        "/api/teams", json={"name": "Rival", "pokemon_ids": [p["id"] for p in outputs[2]["pokemon"]]}
    )
    assert saved.status_code == 201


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
