import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.main import create_app
from app.models import TeamMember


def create(client, ids=None, name="First team"):
    return client.post("/api/teams", json={"name": name, "pokemon_ids": ids or []})


def ids(team):
    return [p["id"] for p in team["pokemon"]]


def test_multiple_teams_order_rename_remove_and_restart(trainer, database_url):
    first = create(trainer, [1, 4, 7]).json()
    second = create(trainer, [25], "Second team").json()
    edited = trainer.put(f"/api/teams/{first['id']}", json={"name": "Starters", "pokemon_ids": [7, 1]})
    assert edited.status_code == 200
    assert ids(edited.json()) == [7, 1]
    assert [t["name"] for t in trainer.get("/api/teams").json()] == ["Starters", "Second team"]
    assert trainer.delete(f"/api/teams/{second['id']}").status_code == 204
    # A new app on the same file serves saved teams with no network access.
    with TestClient(create_app(database_url)) as restarted:
        restarted.post("/api/session", json={"username": "ash"})
        teams = restarted.get("/api/teams").json()
        assert [(t["name"], ids(t)) for t in teams] == [("Starters", [7, 1])]


@pytest.mark.parametrize("roster", [[1, 4, 6, 7, 9, 16, 25], [7, 7], [6, 10034], [-1], [999999], [True]])
def test_invalid_rosters_are_rejected(trainer, roster):
    assert create(trainer, roster).status_code == 422
    assert trainer.get("/api/teams").json() == []


def test_invalid_update_keeps_saved_team(trainer):
    team = create(trainer, [1, 4]).json()
    response = trainer.put(f"/api/teams/{team['id']}", json={"name": "Invalid", "pokemon_ids": [7, 7]})
    assert response.status_code == 422
    saved = trainer.get("/api/teams").json()[0]
    assert (saved["name"], ids(saved)) == ("First team", [1, 4])


def test_different_evolutions_allowed(trainer):
    assert create(trainer, [7, 9]).status_code == 201


def test_delete_removes_members(trainer):
    team = create(trainer, [1, 4]).json()
    assert trainer.delete(f"/api/teams/{team['id']}").status_code == 204
    with Session(trainer.app.state.engine) as db:
        assert db.exec(select(TeamMember)).all() == []


def test_other_profile_cannot_read_modify_or_delete_team(trainer):
    team = create(trainer, [1]).json()
    trainer.post("/api/session", json={"username": "misty"})
    assert trainer.get("/api/teams").json() == []
    assert trainer.put(f"/api/teams/{team['id']}", json={"name": "Stolen", "pokemon_ids": []}).status_code == 404
    assert trainer.delete(f"/api/teams/{team['id']}").status_code == 404


def test_team_name_validation_and_no_session(trainer):
    assert create(trainer, name="   ").status_code == 422
    trainer.delete("/api/session")
    assert create(trainer).status_code == 401
