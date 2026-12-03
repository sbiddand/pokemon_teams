import pytest
from fastapi.testclient import TestClient
from app.main import create_app


def create(client, ids=None, name='First team'):
    return client.post('/api/teams', json={'name': name, 'pokemon_ids': ids or []})


def test_multiple_teams_order_rename_remove_and_restart(trainer, database_url):
    first = create(trainer, [1, 4, 7]).json()
    second = create(trainer, [25], 'Second team').json()
    edited = trainer.put(f"/api/teams/{first['id']}", json={'name': 'Starters', 'pokemon_ids':[7, 1], 'revision':first['revision']})
    assert edited.status_code == 200
    assert [p['id'] for p in edited.json()['pokemon']] == [7, 1]
    assert edited.json()['revision'] == 2
    assert trainer.delete(f"/api/teams/{second['id']}?revision=1").status_code == 204
    # New app/connection on the same file; cached details require no network.
    with TestClient(create_app(database_url)) as restarted:
        restarted.post('/api/session', json={'username':'ash'})
        teams = restarted.get('/api/teams').json()
        assert len(teams) == 1
        assert teams[0]['name'] == 'Starters'
        assert [p['id'] for p in teams[0]['pokemon']] == [7, 1]


@pytest.mark.parametrize('ids', [[1,4,6,7,9,16,25], [7,7], [6,10034], [-1], [999999], [True]])
def test_invalid_rosters_are_rejected(trainer, ids):
    assert create(trainer, ids).status_code == 422
    assert trainer.get('/api/teams').json() == []


def test_different_evolutions_allowed(trainer):
    assert create(trainer, [7,9]).status_code == 201


def test_other_profile_cannot_read_modify_or_delete_team(trainer):
    team = create(trainer, [1]).json()
    trainer.post('/api/session', json={'username':'misty'})
    assert trainer.get('/api/teams').json() == []
    assert trainer.put(f"/api/teams/{team['id']}", json={'name':'Stolen','pokemon_ids':[], 'revision':1}).status_code == 404
    assert trainer.delete(f"/api/teams/{team['id']}?revision=1").status_code == 404


def test_stale_and_invalid_updates_preserve_saved_team(trainer):
    team = create(trainer, [7]).json()
    url = f"/api/teams/{team['id']}"
    assert trainer.put(url, json={'name':'Latest','pokemon_ids':[1,4], 'revision':1}).status_code == 200
    assert trainer.put(url, json={'name':'Stale','pokemon_ids':[25], 'revision':1}).status_code == 409
    assert trainer.delete(url+'?revision=1').status_code == 409
    assert trainer.put(url, json={'name':'Invalid','pokemon_ids':[7,7], 'revision':2}).status_code == 422
    saved = trainer.get('/api/teams').json()[0]
    assert saved['name'] == 'Latest'
    assert [p['id'] for p in saved['pokemon']] == [1,4]


def test_team_name_validation_and_no_session(client, trainer):
    assert create(trainer, name='   ').status_code == 422
    trainer.delete('/api/session')
    assert create(client).status_code == 401
