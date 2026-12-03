import pytest
from app.catalog import TYPES
from app.matchups import effectiveness, pair_score
from tests.fakes import RELATIONS


@pytest.fixture
def chart():
    return {kind: dict(zip(('double_damage_to','half_damage_to','no_damage_to'), RELATIONS.get(kind,([],[],[])))) for kind in TYPES}


def test_type_direction_dual_types_and_immunity(chart):
    assert effectiveness('water',['fire'],chart) == 2
    assert effectiveness('fire',['water'],chart) == 0.5
    assert effectiveness('water',['rock','ground'],chart) == 4
    assert effectiveness('grass',['fire','flying'],chart) == 0.25
    assert effectiveness('electric',['water','ground'],chart) == 0
    assert effectiveness('normal',['ghost'],chart) == 0


def test_pair_score_is_antisymmetric_and_self_neutral(client, chart):
    a,b = client.app.state.catalog.many([4,7])
    assert pair_score(a,b,chart) == pytest.approx(-pair_score(b,a,chart))
    assert pair_score(a,a,chart) == 0
    assert pair_score(b,a,chart) > 0


@pytest.mark.parametrize('size',range(1,7))
def test_difficulties_equal_size_unique_species_ordered_and_repeatable(trainer,size):
    ids=[1,4,7,16,25,150][:size]
    team=trainer.post('/api/teams',json={'name':'Calibration','pokemon_ids':ids}).json()
    url=f"/api/teams/{team['id']}/opponents"
    outputs=[]
    for difficulty in ['easy','medium','hard']:
        response=trainer.post(url,json={'difficulty':difficulty})
        assert response.status_code == 200
        result=response.json()
        assert len(result['pokemon']) == size
        assert len({p['species_id'] for p in result['pokemon']}) == size
        assert len(result['explanations']) == size
        assert result['model_version'] == 'type-stats-v1'
        outputs.append(result)
    assert outputs[0]['score'] <= outputs[1]['score'] <= outputs[2]['score']
    count=len(trainer.app.state.upstream_requests)
    assert trainer.post(url,json={'difficulty':'hard'}).json() == outputs[2]
    assert len(trainer.app.state.upstream_requests) == count
    saved=trainer.post('/api/teams',json={'name':'Rival','pokemon_ids':[p['id'] for p in outputs[2]['pokemon']]})
    assert saved.status_code == 201


def test_empty_team_and_invalid_difficulty(trainer):
    team=trainer.post('/api/teams',json={'name':'Draft','pokemon_ids':[]}).json()
    url=f"/api/teams/{team['id']}/opponents"
    assert trainer.post(url,json={'difficulty':'medium'}).status_code == 422
    assert trainer.post(url,json={'difficulty':'impossible'}).status_code == 422
    assert trainer.app.state.upstream_requests == []


def test_opponent_requires_team_ownership(trainer):
    team=trainer.post('/api/teams',json={'name':'Private','pokemon_ids':[7]}).json()
    url=f"/api/teams/{team['id']}/opponents"
    trainer.post('/api/session',json={'username':'misty'})
    assert trainer.post(url,json={'difficulty':'hard'}).status_code == 404
    trainer.delete('/api/session')
    assert trainer.post(url,json={'difficulty':'hard'}).status_code == 401
